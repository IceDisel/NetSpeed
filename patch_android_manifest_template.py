"""Move python-for-android's extra XML slot into the application element."""

from pathlib import Path

templates = [
    Path(
        ".buildozer/android/platform/python-for-android/"
        "pythonforandroid/bootstraps/_sdl_common/build/templates/AndroidManifest.tmpl.xml"
    ),
    Path(
        ".buildozer/android/platform/build-arm64-v8a/dists/netspeed/"
        "templates/AndroidManifest.tmpl.xml"
    ),
]
root_slot = "    {{ args.extra_manifest_xml }}\n"
application_open = '                 android:extractNativeLibs="true" >\n'
application_slot = application_open + "        {{ args.extra_manifest_xml }}\n"

for template in templates:
    if not template.exists():
        continue
    source = template.read_text(encoding="utf-8")
    if "        {{ args.extra_manifest_xml }}" in source:
        print(f"Already patched: {template}")
        continue
    if root_slot not in source or application_open not in source:
        raise SystemExit(f"Unexpected AndroidManifest template: {template}")

    template.write_text(
        source.replace(root_slot, "", 1).replace(application_open, application_slot, 1),
        encoding="utf-8",
    )
    print(f"Patched {template}")
