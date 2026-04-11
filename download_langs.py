# download_langs.py
# Run this script ONCE while connected to the internet.
# After it finishes, all translation works fully offline.

from argostranslate import package

print("🔄 Updating package index...")
package.update_package_index()
all_packages = package.get_available_packages()

# Language pairs to install (add or remove as needed)
PAIRS = [
    ("en", "hi"),   # English → Hindi
    ("en", "es"),   # English → Spanish
    ("en", "fr"),   # English → French
    ("en", "de"),   # English → German
    ("en", "ar"),   # English → Arabic
    ("en", "ru"),   # English → Russian
    ("en", "it"),   # English → Italian
    ("en", "tr"),   # English → Turkish
    ("en", "pt"),   # English → Portuguese
    ("en", "ko"),   # English → Korean
    ("en", "ja"),   # English → Japanese
    ("en", "zh"),   # English → Chinese
]

print(f"📦 Installing {len(PAIRS)} language packs...\n")

for src, tgt in PAIRS:
    pkg = next(
        (p for p in all_packages if p.from_code == src and p.to_code == tgt),
        None
    )
    if pkg:
        print(f"  ⬇  Downloading {src} → {tgt}...")
        package.install_from_path(pkg.download())
        print(f"  ✓  Installed {src} → {tgt}")
    else:
        print(f"  ✗  Not available: {src} → {tgt}")

print("\n✅ All done! You can now run the app fully offline.")
print("   streamlit run app.py")