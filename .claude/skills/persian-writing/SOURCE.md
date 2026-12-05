# Source

Vendored from [ali2000hos/persian-writing](https://github.com/ali2000hos/persian-writing) at commit `75fcdf3` (version 1.4.0, MIT licence, see `LICENSE`). Files are unchanged.

Left out to keep the repository small; fetch them from the upstream repository if a task needs them:

- `assets/persian_words.txt` (7 MB spell-check dictionary). Without it `persian_cleanup.py --spellcheck` has no dictionary; point `PERSIAN_WORDS` at a downloaded copy to enable it.
- `assets/fonts/` and `scripts/install_fonts.sh`, `scripts/download_fonts.py`. The operator already ships Vazirmatn in `apps/operator/frontend/public/font/`.
- `universal/`, `docs/`, `evals/`, `tests/` and the plugin manifest.

Known issue at this commit: `persian_cleanup.py --edit` turns `../` in Markdown links into `./` (and `../../` into `././`), breaking relative links. Review its diff and restore the links.

To update, copy the same files from a newer upstream commit and change the commit above.
