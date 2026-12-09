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

## Build

```sh
git clone https://github.com/luftaquila/fsk-rules.git
cd fsk-rules
npm ci
npm run build
```

```sh
npm run pdf     # output/rules.pdf
npm run web     # output/web
npm run serve   # web document at http://localhost:8000
npm run clean   # remove .build and output
```
