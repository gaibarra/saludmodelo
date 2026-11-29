"""Encrypted, bounded chunks and isolated inspection of private clinical files."""
import hashlib
import json
import math
import os
import re
import tempfile
from pathlib import Path

from cryptography.fernet import Fernet, InvalidToken
from django.conf import settings

from .document_sandbox import SandboxError, execute

CHUNK = 2_000_000
LIMITS = {'photo': 20_000_000, 'video': 100_000_000, 'paper': 36_000_000}
FORMATS = {
    'jpg': 'image/jpeg', 'png': 'image/png', 'mp4': 'video/mp4', 'mov': 'video/quicktime',
    'webm': 'video/webm', 'pdf': 'application/pdf',
}


class StorageError(Exception):
    pass


def cipher():
    try:
        return Fernet(settings.CLINICAL_STORAGE_KEY.encode())
    except (TypeError, ValueError) as error:
        raise StorageError('storage_unavailable') from error


def attachment_dir(item):
    return settings.CLINICAL_STORAGE / str(item.public_id)


def prefix(item, offset):
    return f'{item.public_id}:{offset}\n'.encode()


def put_chunk(item, offset, data):
    directory = attachment_dir(item)
    settings.CLINICAL_STORAGE.mkdir(mode=0o700, parents=True, exist_ok=True)
    directory.mkdir(mode=0o700, exist_ok=True)
    encrypted = cipher().encrypt(prefix(item, offset) + data)
    with tempfile.NamedTemporaryFile(dir=directory, delete=False) as temporary:
        path = Path(temporary.name)
        try:
            temporary.write(encrypted)
            temporary.flush()
            os.fsync(temporary.fileno())
            temporary.close()
            os.replace(path, directory / str(offset))
        finally:
            path.unlink(missing_ok=True)


def get_chunk(item, offset):
    header = prefix(item, offset)
    try:
        plain = cipher().decrypt((attachment_dir(item) / str(offset)).read_bytes())
    except (OSError, InvalidToken) as error:
        raise StorageError('integrity_failure') from error
    size = min(CHUNK, item.expected_bytes - offset)
    if not plain.startswith(header) or len(plain) != len(header) + size:
        raise StorageError('integrity_failure')
    return plain[len(header):]


def content(item, starts=0, ends=None):
    stop = item.expected_bytes if ends is None else ends
    for offset in range(starts - starts % CHUNK, stop, CHUNK):
        yield get_chunk(item, offset)[max(0, starts-offset):stop-offset]


def attachment_digest(item):
    result = hashlib.sha256()
    for chunk in content(item):
        result.update(chunk)
    return result.hexdigest()


def matched_format(data, category):
    if category == 'paper' and data.startswith(b'%PDF-'):
        return 'pdf'
    if category == 'photo':
        if data.startswith(b'\xff\xd8\xff'):
            return 'jpg'
        if data.startswith(b'\x89PNG\r\n\x1a\n'):
            return 'png'
    if category == 'video':
        if len(data) > 12 and data[4:8] == b'ftyp':
            return 'mov' if data[8:12] == b'qt  ' else 'mp4'
        if data.startswith(b'\x1a\x45\xdf\xa3') and b'webm' in data[:128]:
            return 'webm'
    return ''


def inspect_path(path, item, kind):
    files = {'/input/file': path}
    signatures = settings.DOCUMENT_SIGNATURES
    if not signatures:
        raise StorageError('scanner_unavailable')
    command = [
        '/usr/bin/clamscan', '--database=/signatures', '--cvdcertsdir=/certificates',
        '--no-summary', '--stdout', '--infected', '--fail-if-cvd-older-than=3',
        '--max-filesize=104M', '--max-scansize=115M', '--alert-exceeds-max=yes',
        '--alert-encrypted=yes', '--bytecode=no', '/input/file',
    ]
    code, output = execute(command, files=files, signatures=signatures,
        certificates=settings.DOCUMENT_SCAN_CERTIFICATES, timeout=75, memory=1536 * 1024 * 1024)
    if code == 1 and b' FOUND' in output:
        return {'status': 'rejected', 'reason': 'Archivo rechazado por la inspección de seguridad.'}
    if code:
        raise StorageError('scanner_unavailable')
    if kind == 'pdf':
        code, output = execute(['/usr/bin/pdfinfo','/input/file'], files=files)
        pages = re.search(rb'^Pages:\s+(\d+)\s*$', output, re.M)
        encrypted = re.search(rb'^Encrypted:\s+yes', output, re.M)
        if code or not pages or encrypted or not 1 <= int(pages[1]) <= 1000:
            return {'status': 'rejected', 'reason': 'PDF ilegible, cifrado o fuera del límite de páginas.'}
        return {'status': 'review', 'pages': int(pages[1])}
    candidate = Path('/usr/bin/identify' if item.category == 'photo' else '/usr/bin/ffprobe')
    if not candidate.is_file():
        raise StorageError('media_inspector_unavailable')
    executable = str(candidate.resolve())
    if item.category == 'photo':
        command = [
            executable, '-limit', 'memory', '128MiB', '-limit', 'map', '128MiB',
            '-limit', 'disk', '0', '-format', '%m %w %h', kind + ':/input/file',
        ]
        code, output = execute(command, files=files, timeout=25)
        info = re.fullmatch(rb'(JPEG|PNG) (\d+) (\d+)', output.strip())
        if code or not info or not 0 < int(info[2]) * int(info[3]) <= 32_000_000:
            return {'status': 'rejected', 'reason': 'Imagen ilegible o de resolución excesiva.'}
        return {'status': 'review'}
    command = [executable, '-v', 'error', '-probesize', '8000000', '-analyzeduration', '8000000',
        '-protocol_whitelist', 'file', '-show_entries', 'format=duration:stream=codec_type,codec_name,width,height',
        '-of', 'json', '-i', '/input/file']
    code, output = execute(command, files=files, timeout=30)
    try:
        info = json.loads(output)
        duration = info.get('format',{}).get('duration')
        if not duration or duration == 'N/A':
            # WebM recorded in a browser can omit duration in the container header.
            duration = packet_duration(executable, files)
        duration = float(duration)
        streams = info['streams']
        video = [stream for stream in streams if stream['codec_type'] == 'video']
        supported = len(video) == 1 and video[0]['codec_name'] in {'h264','hevc','vp8','vp9','av1'}
        remaining = [stream for stream in streams if stream['codec_type'] != 'video']
        audio = item.episode.policy.rules.get('video_audio') is True
        acceptable = not remaining or (audio and len(remaining) == 1
            and remaining[0]['codec_type'] == 'audio' and remaining[0]['codec_name'] in {'aac','opus','vorbis'})
        valid = (not code and supported and acceptable and math.isfinite(duration)
            and 0 < duration <= 90 and 0 < video[0]['width'] * video[0]['height'] <= 8_400_000)
    except (KeyError, TypeError, ValueError, IndexError):
        valid = False
    if not valid:
        return {'status': 'rejected', 'reason': 'Video ilegible, de más de 90 segundos, con audio o en formato incompatible.'}
    return {'status': 'review'}


def inspect(item):
    """Never give document parsers access to the encrypted store, credentials or network."""
    try:
        first = get_chunk(item, 0)
        kind = matched_format(first, item.category)
        if not kind:
            return {'status': 'rejected', 'reason': 'Formato incompatible con el tipo de adjunto.'}
        digest = hashlib.sha256()
        with tempfile.TemporaryDirectory(prefix='clinical-scan-', dir=settings.CLINICAL_SCAN_TMP) as folder:
            path = Path(folder) / 'content'
            with path.open('xb') as output:
                for block in content(item):
                    digest.update(block)
                    output.write(block)
            if digest.hexdigest() != item.digest:
                raise StorageError('integrity_failure')
            report = inspect_path(path, item, kind)
        return {**report, 'format': kind}
    except (OSError, SandboxError, StorageError):
        return {'status': 'quarantine', 'reason': 'Inspección pendiente. Solicite verificación al personal autorizado.'}


def packet_duration(executable, files):
    code, output = execute([executable,'-v','error','-protocol_whitelist','file','-select_streams','v:0',
        '-show_entries','packet=pts_time,duration_time','-of','csv=p=0','-i','/input/file'],
        files=files,timeout=30)
    if code:
        raise ValueError('invalid_packet_duration')
    points=[]
    for line in output.splitlines():
        parts=line.split(b',')
        if parts[0] in (b'',b'N/A'):
            continue
        elapsed=float(parts[0])
        interval=float(parts[1]) if len(parts)>1 and parts[1] not in (b'',b'N/A') else 0
        if math.isfinite(elapsed) and math.isfinite(interval) and elapsed>=0 and interval>=0:
            points.append(elapsed+interval)
    return max(points,default=0)
