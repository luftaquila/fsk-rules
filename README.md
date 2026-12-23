# Formula Student Korea 규정

## Prerequisites

- Node.js 26
- Git
- xz (Linux only)

```powershell
# Windows
winget install -e --id OpenJS.NodeJS.LTS
winget install -e --id Git.Git
Set-ExecutionPolicy -Scope CurrentUser RemoteSigned
```

```sh
git clone https://github.com/luftaquila/fsk-rules.git
cd fsk-rules
npm ci
```

## Build

```sh
npm run build   # web, PDF and single HTML file into output
npm run serve   # live preview at localhost:5173
npm run format  # format rules.md with Prettier
npm run clean   # remove .build and output
```
