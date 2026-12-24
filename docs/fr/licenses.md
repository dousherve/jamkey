# Licences, noms et prods

[English](../licenses.md)

Ce que la licence de jamkey permet, avec quoi il est construit, et ce qu'il faut savoir avant de sortir un morceau.

## jamkey

Copyright (C) 2026 dousherve.

jamkey est un logiciel libre : tu peux le redistribuer et le modifier selon les termes de la [GNU Affero General Public License](https://github.com/dousherve/jamkey/blob/main/LICENSE), version 3 uniquement (`AGPL-3.0-only`). Il est fourni sans aucune garantie.

En bref : sers-t'en, change-le, partage-le. Si tu partages une version modifiée, ou si des gens s'en servent à travers un réseau, donne-leur son code source sous la même licence. Ce résumé ne remplace pas la licence, qui est en anglais.

Ce que tu fais avec jamkey est à toi. La licence concerne le programme, pas tes morceaux.

## Avec quoi il est construit

L'installation télécharge tout ça, ou se sert de ce qui est déjà sur ton Mac. Rien de tout ça n'est dans le dépôt de jamkey.

| | Ce que ça fait pour jamkey | Licence |
|---|---|---|
| [Essentia](https://essentia.upf.edu) | trouve la tonalité et le BPM à l'écoute | AGPL-3.0-only |
| [yt-dlp](https://github.com/yt-dlp/yt-dlp) | télécharge et cherche sur YouTube | Unlicense |
| [Deno](https://deno.com) | fait tourner ce dont yt-dlp a besoin pour YouTube | MIT |
| [FFmpeg](https://ffmpeg.org) | convertit le son | LGPL-2.1-or-later, ou GPL pour la plupart des versions prêtes à l'emploi |
| [imageio-ffmpeg](https://github.com/imageio/imageio-ffmpeg) | apporte un FFmpeg prêt à l'emploi | BSD-2-Clause, et GPL pour le FFmpeg qu'il contient |
| [NumPy](https://numpy.org) | fait les calculs | BSD-3-Clause, avec des parties sous d'autres licences permissives |
| [sounddevice](https://github.com/spatialaudio/python-sounddevice), avec [PortAudio](https://www.portaudio.com) | enregistre la carte son | MIT |
| [Python](https://www.python.org) | fait tourner l'assistant | PSF-2.0 |

sounddevice et Essentia apportent aussi [cffi](https://cffi.readthedocs.io) (MIT-0), [pycparser](https://github.com/eliben/pycparser) (BSD-3-Clause), [PyYAML](https://pyyaml.org) et [six](https://github.com/benjaminp/six) (MIT). Sur les Mac Intel avec macOS 12 à 14, Essentia a aussi besoin de [SDL2](https://www.libsdl.org) (Zlib).

Toutes vont avec l'AGPL, version 3. Essentia est sous la même licence que jamkey. FFmpeg, yt-dlp et Deno tournent comme des programmes séparés.

Une seule partie est dans le dépôt de jamkey : `helper/bars.npz`, dont `helper/bars.py` se sert pour entendre où commencent les mesures d'une prod. C'est le petit modèle de [Beat This!](https://github.com/CPJKU/beat_this), fait par Francesco Foscarin, Jan Schlüter et Gerhard Widmer pour [leur article de 2024](https://arxiv.org/abs/2407.21658), dans un fichier plus petit. `bars.py` refait leur code avec NumPy. Sa licence :

```text
MIT License

Copyright (c) 2024 Institute of Computational Perception, JKU Linz, Austria

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
```

Le site, dans `site/`, a ses petits morceaux à lui, avec leurs licences à côté.

## Les noms

jamkey n'a aucun lien avec Ableton, Antares, Focusrite ou Google, et ils ne l'ont pas approuvé. Ableton et Live, AutoTune et Auto-Tune, Focusrite, Scarlett et Vocaster, YouTube et Chrome, et les autres noms de ces pages appartiennent à leurs propriétaires. Ils sont là pour dire avec quoi jamkey marche.

## Avant de sortir un morceau

Les prods appartiennent à leurs beatmakers. « Free » veut souvent dire gratuit tant que tu ne gagnes pas d'argent avec, et à condition de créditer : lis la description, et achète la licence avant de sortir quoi que ce soit. Dans chaque projet, `Beat.txt` donne le nom du beatmaker et le lien.

Les [conditions d'utilisation](https://www.youtube.com/t/terms) de YouTube n'autorisent pas le téléchargement, sauf là où YouTube le propose, ou avec son accord et celui des ayants droit. jamkey télécharge le son d'une prod pour écouter sa tonalité, pour la garder avec une jam, et quand tu le demandes. Te servir de ces fonctions, c'est ta décision et ta responsabilité.
