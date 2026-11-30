# Making a New Niggun

1. **Create the folder**
   ```bash
   uv run tools/seed_niggun.py "Title" --key "e minor" --time 6/8 --tempo 50 --tags shabbat
   cd data/niggun-NNN-title
   ```
   (`--dry-run` to preview, `--variant-of 027` for a new arrangement of 027.)

2. **Add the words.** Fill in `words_he.txt` and `words_en.txt` (one phrase per line, same number of
   lines) and `words_as_ashk.txt`. Then:
   ```bash
   uv run --with fire python ../../tools/as2th.py words_as_ashk.txt > words_th_en.txt
   ```

3. **Write the melody** in the `.ly` file, with its lyrics taken from `words_th_en.txt`. Check it with `./run.sh q` (PDF only, fast).

4. **Add the words page** at the bottom of the `.ly`:
   ```bash
   uv run --with fire python ../../tools/align_text.py words_en.txt words_he.txt
   ```
   Paste the output where the template says `TODO: words markup`.

5. **Full render:** `./run.sh` (adds the MP3). Listen and check the PDF.

6. **Publish** (only when finished; it goes live right away):
   ```bash
   git add . && git commit -m "New niggun Title"
   cd ../.. && ./update_website.sh --dry-run   # check
   ./update_website.sh                          # push live
   ```
