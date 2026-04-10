"""Genera archivo de información de versión para PyInstaller (Windows .exe metadata)."""

VERSION = "1.3.0"
parts = VERSION.split(".")
major, minor, patch = int(parts[0]), int(parts[1]), int(parts[2])

version_info = f"""# UTF-8
VSVersionInfo(
  ffi=FixedFileInfo(
    filevers=({major}, {minor}, {patch}, 0),
    prodvers=({major}, {minor}, {patch}, 0),
    mask=0x3f,
    flags=0x0,
    OS=0x40004,
    fileType=0x1,
    subtype=0x0,
    date=(0, 0),
  ),
  kids=[
    StringFileInfo(
      [
        StringTable(
          u'040904B0',
          [
            StringStruct(u'CompanyName', u'Cenipalma'),
            StringStruct(u'FileDescription', u'InformeLab - Generador de Informes Microbiologicos'),
            StringStruct(u'FileVersion', u'{VERSION}'),
            StringStruct(u'InternalName', u'InformeLab'),
            StringStruct(u'OriginalFilename', u'InformeLab.exe'),
            StringStruct(u'ProductName', u'InformeLab'),
            StringStruct(u'ProductVersion', u'{VERSION}'),
            StringStruct(u'LegalCopyright', u'Cenipalma 2026'),
          ],
        ),
      ],
    ),
    VarFileInfo([VarStruct(u'Translation', [1033, 1200])]),
  ],
)
"""

if __name__ == "__main__":
    with open("version_info.txt", "w", encoding="utf-8") as f:
        f.write(version_info)
    print(f"version_info.txt generado para v{VERSION}")
