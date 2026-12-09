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
npm run build   # web document in output, with output/rules.pdf
npm run serve   # live preview of the web document and PDF at http://localhost:8000
npm run clean   # remove .build and output
```
