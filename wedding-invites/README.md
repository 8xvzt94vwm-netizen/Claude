# Riya & Udit: animated wedding invites

Two directions, same words.

| | Web invite | Film for WhatsApp and Instagram |
|---|---|---|
| **The palace** (journey): paper doors, silk curtains, a garden, then each function | `riya-udit/index.html` | `riya-udit-palace.mp4` |
| **The sunrise** (spiritual): drapes open on a trishul at dawn, then the ceremonies page by page | `riya-udit/divine.html` | `riya-udit-divine.mp4` |

The films are not stored here (about 50 MB); `film.js` makes them in a few minutes.

Words live in the two HTML files. After changing them, film again:

    node film.js index
    node film.js divine

`music.py` writes both soundtracks (original, no licence needed). `blender/` holds the 3D scenes: `PY=<python with bpy> RAW=<folder> ./render_all.sh`, then `python3 to_web.py <folder>`.
