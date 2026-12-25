# Repository workflow

- This is the Amoleo OS front page, art converters, web patcher and the files the menus share. Menu code is in Amoleo-OS-GBA, Amoleo-OS-GB and Amoleo-OS-SNES.
- GBA and GB include this repo as the submodule `hub/`. After changing a converter or anything in `shared/`, update the submodule in both and test them.
- Keep GPL-2.0-only code (SNES) and this GPL-3.0 code apart: never copy between them.
- Use local Git and GitHub CLI for commits, pushes and repository checks. Do not use browser or computer-control automation for GitHub work.
- Keep generated work directories, local credentials, build caches and compiler outputs out of Git. Retain required licenses and notices.
- Use normal fast-forward pushes; do not rewrite published history.
- Push or publish releases only when requested by the maintainer.
