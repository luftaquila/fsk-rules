# Formula Student Korea 차량기술규정

## Build

Prerequisites
- Node.js 24
- `unzip`
- `tar` (and `xz` on Linux)

```sh
npm ci          # first, and after package-lock.json changes
npm run build   # PDF and web document
npm run pdf     # out/rules.pdf
npm run web     # out/web
npm run serve   # web document at http://localhost:8000
npm run clean   # remove .build and out
```

Pandoc and Typst are downloaded on the first build.
