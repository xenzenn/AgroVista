"""Protocol 2: complete, checkpointed DuckDB snapshots, built ONLY on Actions.

The dashboard receives verified bytes; it never rewrites historical price rows.
Parts are kept smaller than the GitHub release asset limit and streamed to disk.
"""
from contextlib import nullcontext
from datetime import date, datetime, timezone
from pathlib import Path
import hashlib
import os
import re
import shutil
import tempfile
import urllib.request
import zipfile

from cloud_database import DATABASE_SHA256
from update_bundle import (EXTERNAL, REQUIRED, STATE_TABLE, connect, current_state,
                           sha256, validate_forecasts)

PART_BYTES = 1024**3
BLOCK_BYTES = 4 * 1024**2
MAX_SNAPSHOT_BYTES = 64 * 1024**3
MAX_EXTERNAL_BYTES = 512 * 1024**2
STATE_FIELDS = ('update_id', 'cutoff', 'source_last', 'forecast_today', 'generated_at')
DIGEST = re.compile(r'[0-9a-f]{64}')


def _check_manifest(m):
    """Validate the complete protocol before touching the local database."""
    if m.get('protocol') != 2 or m.get('base_sha256') != DATABASE_SHA256:
        raise ValueError('Unexpected snapshot protocol or initial database')
    uid = m.get('update_id', '')
    if not isinstance(uid, str) or not re.fullmatch(r'[A-Za-z0-9_-]{1,80}', uid):
        raise ValueError('Invalid snapshot update ID')
    for key in ('cutoff', 'source_last', 'forecast_today'):
        if date.fromisoformat(m[key]).isoformat() != m[key]:
            raise ValueError('Invalid snapshot date')
    if m['source_last'] < m['cutoff']:
        raise ValueError('Snapshot source date precedes cutoff')
    if datetime.fromisoformat(m['generated_at']).tzinfo is None:
        raise ValueError('Missing snapshot timestamp timezone')
    total = m['snapshot_bytes']
    if type(total) is not int or not 0 < total <= MAX_SNAPSHOT_BYTES:
        raise ValueError('Invalid snapshot size')
    if not DIGEST.fullmatch(m.get('snapshot_sha256', '')):
        raise ValueError('Invalid snapshot checksum')
    parts = m['parts']
    if not isinstance(parts, list) or not 1 <= len(parts) <= 1024:
        raise ValueError('Invalid snapshot parts')
    size = 0
    for index, part in enumerate(parts, 1):
        if part['name'] != f'snapshot-{uid}-{index:04d}.part':
            raise ValueError('Missing or incorrectly ordered snapshot part')
        n = part['bytes']
        if type(n) is not int or not 0 < n <= PART_BYTES:
            raise ValueError('Invalid snapshot part size')
        if not DIGEST.fullmatch(part.get('sha256', '')):
            raise ValueError('Invalid snapshot part checksum')
        size += n
    if size != total:
        raise ValueError('Snapshot part sizes do not match total')
    files = m.get('external', {})
    if not isinstance(files, dict) or set(files) - set(EXTERNAL):
        raise ValueError('Unexpected external file')
    if any(not DIGEST.fullmatch(d) for d in files.values()):
        raise ValueError('Invalid external checksum')
    asset = m.get('external_asset')
    if files:
        if not isinstance(asset, dict) or asset['name'] != f'external-{uid}.zip':
            raise ValueError('Missing external data archive')
        if type(asset['bytes']) is not int or not 0 < asset['bytes'] <= MAX_EXTERNAL_BYTES:
            raise ValueError('Invalid external archive size')
        if not DIGEST.fullmatch(asset.get('sha256', '')):
            raise ValueError('Invalid external archive checksum')
    elif asset is not None:
        raise ValueError('Unexpected external archive')


def bind_assets(m, assets, public_url):
    """Resolve only assets listed by GitHub, not arbitrary URLs in a manifest."""
    _check_manifest(m)
    by_name = {}
    for a in assets:
        if a.get('state') == 'uploaded':
            by_name.setdefault(a['name'], []).append(a)
    for part in [*m['parts'], *([m['external_asset']] if m.get('external_asset') else [])]:
        matches = by_name.get(part['name'], [])
        if len(matches) != 1 or int(matches[0]['size']) != part['bytes']:
            raise ValueError('Snapshot asset missing, duplicated or wrong size: ' + part['name'])
        part['download_url'] = public_url(matches[0]['browser_download_url'])
    return m


def publish_snapshot(database, output, update_id, cutoff, external_dir, upload,
                     expected_today=None):
    """Validate and checkpoint on the runner, then upload one part at a time.

    upload(path) must raise on failure. The caller advertises the manifest last.
    No complete manifest is published if any part fails.
    """
    if not re.fullmatch(r'[A-Za-z0-9_-]{1,80}', update_id):
        raise ValueError('Invalid update ID')
    cutoff = date.fromisoformat(str(cutoff)).isoformat()
    database, output = Path(database), Path(output)
    output.mkdir(parents=True, exist_ok=True)
    with connect(database) as con:
        available = {r[0] for r in con.execute('SHOW TABLES').fetchall()}
        required = REQUIRED | {'agrovista_overview_precomputed_v1'}
        if required - available:
            raise ValueError('Missing snapshot tables: ' + ', '.join(sorted(required - available)))
        forecast_today = validate_forecasts(con, expected_today)
        source_last = str(con.execute('SELECT MAX(CAST(date AS DATE)) FROM clean_joined_prices').fetchone()[0])
        if source_last < cutoff or source_last == 'None':
            raise ValueError('Invalid latest price date')
        m = {'protocol': 2, 'base_sha256': DATABASE_SHA256, 'update_id': update_id,
             'cutoff': cutoff, 'source_last': source_last, 'forecast_today': forecast_today,
             'generated_at': datetime.now(timezone.utc).isoformat(),
             'parts': [], 'external': {}, 'external_asset': None}
        con.execute('BEGIN')
        try:
            con.execute(f'CREATE TABLE IF NOT EXISTS {STATE_TABLE}(update_id VARCHAR,cutoff VARCHAR,source_last VARCHAR,forecast_today VARCHAR,generated_at VARCHAR)')
            con.execute(f'DELETE FROM {STATE_TABLE}')
            con.execute(f'INSERT INTO {STATE_TABLE} VALUES (?,?,?,?,?)', [m[k] for k in STATE_FIELDS])
            con.execute('COMMIT')
        except Exception:
            con.execute('ROLLBACK')
            raise
        con.execute('CHECKPOINT')

    wal = Path(str(database) + '.wal')
    if wal.exists() and wal.stat().st_size:
        raise RuntimeError('Database WAL is not empty after checkpoint')
    m['snapshot_bytes'] = database.stat().st_size
    if not 0 < m['snapshot_bytes'] <= MAX_SNAPSHOT_BYTES:
        raise ValueError('Snapshot size exceeds publication limit')
    # One temporary part on disk; memory stays bounded by BLOCK_BYTES.
    full = hashlib.sha256()
    with database.open('rb') as source:
        index = 0
        remaining = m['snapshot_bytes']
        while remaining:
            index += 1
            path = output / f'snapshot-{update_id}-{index:04d}.part'
            length = min(remaining, PART_BYTES)
            left = length
            digest = hashlib.sha256()
            try:
                with path.open('wb') as out:
                    while left:
                        block = source.read(min(left, BLOCK_BYTES))
                        if not block:
                            raise OSError('Database truncated during publication')
                        out.write(block)
                        digest.update(block)
                        full.update(block)
                        left -= len(block)
                upload(path)
                m['parts'].append({'name': path.name, 'bytes': length, 'sha256': digest.hexdigest()})
                remaining -= length
            finally:
                path.unlink(missing_ok=True)
        if source.read(1):
            raise OSError('Database grew during publication')
    m['snapshot_sha256'] = full.hexdigest()

    if external_dir:
        files = [Path(external_dir) / n for n in EXTERNAL if (Path(external_dir) / n).is_file()]
        if files:
            path = output / f'external-{update_id}.zip'
            try:
                if sum(f.stat().st_size for f in files) > MAX_EXTERNAL_BYTES:
                    raise ValueError('External files exceed size limit')
                with zipfile.ZipFile(path, 'w', zipfile.ZIP_DEFLATED, compresslevel=3) as archive:
                    for f in files:
                        m['external'][f.name] = sha256(f)
                        archive.write(f, f.name)
                size = path.stat().st_size
                if size > MAX_EXTERNAL_BYTES:
                    raise ValueError('External archive exceeds size limit')
                m['external_asset'] = {'name': path.name, 'bytes': size, 'sha256': sha256(path)}
                upload(path)
            finally:
                path.unlink(missing_ok=True)

    _check_manifest(m)
    return m


def _download(part, output, public_url, full=None, progress=None):
    """Stream a release asset into an already-open file and verify its bytes."""
    request = urllib.request.Request(public_url(part['download_url']),
                                     headers={'User-Agent': 'AgroVista-refresh'})
    digest = hashlib.sha256()
    count = 0
    with urllib.request.urlopen(request, timeout=120) as response:
        while True:
            block = response.read(BLOCK_BYTES)
            if not block:
                break
            count += len(block)
            if count > part['bytes']:
                raise ValueError('Snapshot asset is larger than expected')
            output.write(block)
            digest.update(block)
            if full is not None:
                full.update(block)
            if progress:
                progress(len(block))
    if count != part['bytes'] or digest.hexdigest() != part['sha256']:
        raise ValueError('Incomplete or corrupt snapshot asset: ' + part['name'])


def _needs_update(database, manifest):
    state = current_state(database) if database.is_file() else None
    if not state:
        return True
    if state['update_id'] == manifest['update_id']:
        return False
    if (state['cutoff'] != manifest['cutoff'] or
        datetime.fromisoformat(state['generated_at']) > datetime.fromisoformat(manifest['generated_at']) or
        state['source_last'] > manifest['source_last'] or
        state['forecast_today'] > manifest['forecast_today']):
        raise ValueError('Snapshot would change baseline range or roll data backwards')
    return True


def install_snapshot(database, m, public_url, lock=None, external_dir=None, progress=None):
    """Download to a sibling file; verify and atomically promote under query lock."""
    _check_manifest(m)
    database = Path(database)
    database.parent.mkdir(parents=True, exist_ok=True)
    with lock if lock is not None else nullcontext():
        if not _needs_update(database, m):
            return False
    extra = m['external_asset']['bytes'] if external_dir and m.get('external_asset') else 0
    if shutil.disk_usage(database.parent).free < m['snapshot_bytes'] + extra + 128*1024**2:
        raise OSError('Insufficient free disk space for safe snapshot replacement')

    with tempfile.TemporaryDirectory(prefix='cloud_snapshot_', dir=database.parent) as folder:
        temp = Path(folder)
        candidate = temp / 'agrovista.duckdb'
        received = 0
        full = hashlib.sha256()
        print(f"[AgroVista snapshot] downloading {m['update_id']}: {m['snapshot_bytes']/1024**2:.1f} MiB", flush=True)

        def report(n):
            nonlocal received
            received += n
            if progress:
                progress(received, m['snapshot_bytes'])

        with candidate.open('wb') as out:
            for part in m['parts']:
                _download(part, out, public_url, full, report)
                print(f"[AgroVista snapshot] verified {part['name']}", flush=True)
            out.flush()
            os.fsync(out.fileno())
        if received != m['snapshot_bytes'] or full.hexdigest() != m['snapshot_sha256']:
            raise ValueError('Complete snapshot checksum mismatch')

        # A few small read-only metadata queries; expensive verification was done on Actions.
        state = current_state(candidate)
        if not state or any(state[k] != m[k] for k in STATE_FIELDS):
            raise ValueError('Database snapshot metadata does not match manifest')
        with connect(candidate, True) as con:
            tables = {r[0] for r in con.execute('SHOW TABLES').fetchall()}
            if (REQUIRED | {'agrovista_overview_precomputed_v1'}) - tables:
                raise ValueError('Required dashboard table missing in snapshot')

        # Only the runner needs its external source cache, not the Streamlit app.
        staged = []
        if external_dir and m.get('external_asset'):
            zipped_path = temp / 'external.zip'
            with zipped_path.open('wb') as out:
                _download(m['external_asset'], out, public_url)
            with zipfile.ZipFile(zipped_path) as archive:
                info = archive.infolist()
                if (len(info) != len(m['external']) or set(archive.namelist()) != set(m['external'])
                    or sum(i.file_size for i in info) > MAX_EXTERNAL_BYTES):
                    raise ValueError('Unexpected external archive contents')
                for name, digest in m['external'].items():
                    path = temp / name
                    with archive.open(name) as src, path.open('wb') as dst:
                        shutil.copyfileobj(src, dst, BLOCK_BYTES)
                    if sha256(path) != digest:
                        raise ValueError('External cache checksum mismatch')
                    staged.append((path, name))

        with lock if lock is not None else nullcontext():
            if not _needs_update(database, m):
                return False
            wal = Path(str(database) + '.wal')
            if wal.exists() and wal.stat().st_size:
                raise RuntimeError('Local database WAL is not empty; refusing unsafe replacement')
            if wal.exists():
                wal.unlink()
            os.replace(candidate, database)
        # Runner stops before refreshing if restoring its source files fails.
        if staged:
            dest = Path(external_dir)
            dest.mkdir(parents=True, exist_ok=True)
            for path, name in staged:
                # Source and destination may be on separate file systems.
                fd, tmp_name = tempfile.mkstemp(prefix='.restore_', dir=dest)
                try:
                    with os.fdopen(fd, 'wb') as out, path.open('rb') as src:
                        shutil.copyfileobj(src, out, BLOCK_BYTES)
                    os.replace(tmp_name, dest / name)
                finally:
                    Path(tmp_name).unlink(missing_ok=True)
    print(f"[AgroVista snapshot] installed {m['update_id']} | prices {m['source_last']} | forecast {m['forecast_today']}", flush=True)
    return True
