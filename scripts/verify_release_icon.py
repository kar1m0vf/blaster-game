"""Prove that the Windows PE contains all frames of the chosen source ICO."""
import hashlib
import json
from pathlib import Path
import struct
import sys

import pefile


def digest(data):
    return hashlib.sha256(data).hexdigest()


def ico_frames(icon):
    data = Path(icon).read_bytes()
    reserved, kind, count = struct.unpack_from("<HHH", data)
    if reserved or kind != 1 or count <= 0 or len(data) < 6 + 16 * count:
        raise ValueError("Invalid ICO header or frame directory")
    frames = set()
    for i in range(count):
        n, offset = struct.unpack_from("<II", data, 6 + 16 * i + 8)
        if n <= 0 or offset < 6 + count * 16 or offset + n > len(data):
            raise ValueError("Invalid ICO frame span")
        frames.add(digest(data[offset:offset+n]))
    return frames


def embedded_frames(path):
    with pefile.PE(str(path), fast_load=True) as image:
        image.parse_data_directories(directories=[pefile.DIRECTORY_ENTRY["IMAGE_DIRECTORY_ENTRY_RESOURCE"]])
        resources = {item.id: item.directory for item in image.DIRECTORY_ENTRY_RESOURCE.entries if item.id}
        if pefile.RESOURCE_TYPE["RT_GROUP_ICON"] not in resources:
            raise ValueError("PE has no icon group resource")
        icons = resources.get(pefile.RESOURCE_TYPE["RT_ICON"])
        if icons is None:
            raise ValueError("PE has no icon frames")
        out = set()
        for resource in icons.entries:
            for lang in resource.directory.entries:
                meta = lang.data.struct
                data = image.get_data(meta.OffsetToData, meta.Size)
                if len(data) != meta.Size:
                    raise ValueError("Truncated PE icon resource")
                out.add(digest(data))
        return out


if __name__ == "__main__":
    exe, icon = sys.argv[1:3]
    expected, actual = ico_frames(icon), embedded_frames(exe)
    if not expected.issubset(actual):
        raise SystemExit("EXE icon does not match all source ICO frames")
    print(json.dumps({"source_icon_sha256": digest(Path(icon).read_bytes()), "matching_frames": len(expected)}))
