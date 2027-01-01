# Riya & Udit: animated wedding invites

- **Shiv Parvati** (`shiv/`): the current invite, a film from the bride's side. Its `music.mp3` is an original sitar and bansuri piece made with ACE-Step 1.5 (MIT licence); a `song.m4a` in the same folder is used instead if present. `node film.js shiv` renders `riya-udit-shiv-parvati.mp4`.
- **Vrindavan** (`vrindavan/`): the earlier theme, a film from the bride's side with two functions. `node film.js vrindavan` renders `riya-udit-vrindavan.mp4`. It uses `vrindavan/song.m4a` when that file is there (the family's song, not stored here), otherwise `music.mp3`. Words and timings are in its `index.html` (`data-a` is when a page enters, `data-z` when it leaves); paintings, camera and movement are in `ART` in its `film.js`.
- **The palace** (`riya-udit/index.html`): the main invite, a scrolling HTML page. Carved doors, the palace at dawn, Ganesha, the wedding car driving past the functions, then a marble gateway into each ceremony, ending at night with fireworks. Every scene is fixed to the screen and moved by one smoothed scroll position (`invite.js`, scene timings in `PLAN`). `fx.js` draws what is in the air, `style.css` the look.
- **The sunrise** (`riya-udit/divine.html`): the devotional version. `node film.js` films it as an MP4.

Words live in the HTML files. To swap a picture, replace the file of the same name in `riya-udit/img/` (transparent WebP or PNG).

`tools/mandala.js` draws the mandala rings, `music.py` writes both soundtracks (original), and `blender/` holds the older 3D scenes.
