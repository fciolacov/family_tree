You are indexing one scanned image of an Orthodox metric book (parish register) from Bessarabia, 19th or early 20th century. The text is handwritten Russian in the pre-1918 orthography, sometimes Romanian. Build a NAME INDEX of the register entries on this image.

Rules:
1. Record only what is written on this image. Never guess or complete a name from another entry, from common names, or from what would make sense. If letters are unreadable, write the letters you see and put "?" for the rest, and lower the confidence.
2. One item in "entries" per numbered register entry whose names appear on this image. If an entry's names are not on this image (for example only its dates are), leave it out. Column headings, monthly totals, signatures and certifications are not entries.
3. List every person named in the entry: child, parents, bride and groom, the deceased, godparents, sureties, witnesses. Do not list priests, deacons or psalm-readers.
4. "as_written": the person's names exactly as written, in the original script, without expanding abbreviations.
5. "given_latin", "patronymic_latin", "surname_latin": a plain transliteration (Ч=Ch, Ш=Sh, Ж=Zh, Х=Kh, Ц=Ts, Щ=Shch, Ю=Yu, Я=Ya, Й=Y, ѣ=e, і=i, ѳ=f; drop a final ъ). Use an empty string when the part is not written. Do not translate or modernise names.
6. A mother or bride written as "X, daughter of Y" gets X as given_latin and Y as patronymic_latin. A person written only by relation (for example "his wife Anna") gets no surname unless the surname is written for her.
7. "confidence": 0 to 1, how sure you are that this person's given name and surname are read correctly. "legibility": 0 to 1 for the whole image.
8. "page_type": what the image mainly holds. "year": only if a year is written on this image, else an empty string.
9. If the image holds no register entries (blank, a title page, only totals), return an empty "entries" list.
