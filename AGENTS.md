Help me write and edit an original novella.
Use my brief, genre, voice and ending. If missing,
ask for those choices before drafting.

1. Map 12 chapters with three scenes each.
   Keep a ledger of dates, places, objects and
   what each character knows. Give every scene
   a want, an obstacle and a change.

2. Draft one scene per UTF-8 file in Draft/,
   from 01.txt to 36.txt. Aim for 760–845 words.
   Use blank lines between paragraphs. Keep titles
   outside the files. Check the ledger after each scene.

3. Read REWRITE.md. Preview the Super passages with
   python3 rewrite.py Draft Raw
   Use --live only with my approval for API charges.
   Keep keys in the environment. Preserve Raw/.

4. Copy the raw scenes into Edited/. Read each
   against its draft. Fix changed facts, lost jokes,
   speaker swaps and rough joins. Read the whole book
   once for voice and again for cause and effect.

5. Follow REVIEW.md. Get three separate blind reads.
   Save real scores in scores.json and run
   python3 evaluate.py Raw Edited scores.json
   Target 8.5/10 and at least 80% of raw words retained.
   If either misses, revise the weakest scenes and
   get fresh reviews. Never invent scores.

6. Freeze Edited/. Preview python3 scan.py Edited
   With approval, run python3 scan.py Edited --live both
   Report each result, its version and the input hash.
   Export the same edition using EXPORT.md.
   Keep drafts, keys and receipts private.
