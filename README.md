# FSK 차량기술규정

Formula Student Korea 차량기술규정의 원문과, 원문에서 PDF와 웹 문서를 만드는 빌드 도구입니다.

## 빌드

필요한 것: Node.js 24, npm, `unzip`, `tar`(xz 압축 해제 가능), `make`

```sh
make            # PDF와 웹 문서
make pdf        # out/rules.pdf
make web        # out/web/ (게시 경로는 BASE, 기본값 /)
make web BASE=/게시/경로/
make serve      # out/web을 http://localhost:8000 에서 보기 (BASE=/ 일 때, Python 3 필요)
make clean      # .build/, out/ 삭제
```

첫 빌드 때 `npm ci`로 Node 패키지를 설치하고, `tools/fetch.ts`가 아래 도구를 내려받아 SHA-256을 확인한 뒤 `.tools/bin/`에 둡니다. 빌드는 이 버전이 아니면 멈춥니다.

- Pandoc 3.10
- Typst 0.15.1

글꼴은 저장소의 `fonts/`에 있는 Pretendard 1.3.9(Regular, Medium, Bold)만 씁니다. 시스템에 설치된 글꼴은 쓰지 않습니다.

Node 패키지는 `package-lock.json`에 버전과 무결성 해시까지 고정되어 있습니다. 그래서 같은 원문이면 언제 빌드해도 같은 PDF가 나옵니다. PDF에 기록되는 생성 시각만 빌드할 때마다 달라지는데, `SOURCE_DATE_EPOCH`를 정하면 그것까지 같아집니다.

## 구조

```text
rules.md                  규정 원문
images/                    원문의 그림
config/
  numbering.yml            번호 규칙: 파트 문자, 장·절·조항 번호, 그림 번호
  web.yml                  웹 문서: 주소에 쓸 영문 이름, 칩 색과 모양
  pdf-style.typ            PDF 모양과 칩
  pdf-settings.typ         원문 머리말의 설정(제목, 목차 등)을 PDF 모양에 넘김
fonts/                     Pretendard 1.3.9와 라이선스(SIL Open Font License 1.1)
tools/
  pdf.ts                   PDF 빌드: Pandoc → Typst
  web.ts                   웹 문서 빌드: markdown-it → VitePress
  fetch.ts                 Pandoc, Typst 내려받기
  typst/                   Pandoc 템플릿, Lua 필터, 번호를 적용하는 document-format.typ
  lib/                     번호 계산과 웹 변환 (PDF와 웹이 같은 번호 계산을 씀)
```

파일과 폴더 이름에는 연도를 넣지 않습니다. 해마다 바꾸는 것은 `rules.md`의 머리말(`title`, `web-title`)과 본문입니다.

## 원문 작성법

- 머리말(맨 위 `---` 사이): `title`은 PDF 표지와 바닥글의 제목, `subtitle`은 그 아래 줄, `web-title`은 웹 문서의 사이트 이름과 첫 페이지 제목입니다. `split-level: 2`는 웹 문서를 장마다 한 페이지로 나누고, `toc-depth: 3`은 PDF 목차에 절까지 싣습니다.
- `# T 공통 기술 사항 {#part-t}`: 파트. `config/numbering.yml`의 `headings.rules`가 제목 앞 문자(A, T, CF, EF, S, D, 부록)를 보고 파트로 인식합니다.
- `## 일반 섀시 설계 {#section-chassis-design}`, `### 메인 롤 후프 {#section-main-hoop}`: 장과 절. 번호(`T 3`, `T 3.9`)는 파트마다 새로 매깁니다.
- `#### 조항 {#clause-main-hoop-inclination}`: 조항 하나. 제목 "조항"은 화면에 나오지 않고 `T 3.9.2` 같은 번호만 붙습니다. 문서에 있는 조항만 번호를 차지합니다.
- `{#…}`: 라벨. 파트는 `part-`, 장·절은 `section-`, 조항은 `clause-`, 그림은 `fig-` 뒤에 내용을 나타내는 영어 소문자 단어를 하이픈으로 잇습니다. 라벨은 문서 안에서 겹치지 않아야 하며, 번호가 아니라 내용을 나타내므로 조항을 옮겨도 고치지 않습니다.
- `\ref{clause-main-hoop-inclination}`, `\ref{part-t}`, `\ref{fig-aero}`: 라벨로 조항·파트·그림 번호를 참조합니다. 화면에는 그때의 번호(`T 3.9.2`)가 나오고, PDF와 웹 모두 링크가 됩니다.
- `![캡션](images/x.png){#fig-x width=90%}`: 그림. "그림 N: 캡션"으로 번호가 붙습니다. 그림 파일은 `images/`에 두고, 웹 문서에서도 같은 이름(`images/x.png`)으로 게시됩니다.
- `[EF]`, `[CF]`, `[HY]`, `[모노코크]`, `[2028년 도입]`: 칩. `[20NN년 도입]`은 연도와 관계없이 같은 칩입니다. PDF 모양은 `config/pdf-style.typ`, 웹 모양은 `config/web.yml`에서 정합니다. 인용문(`> …`)의 마지막 문단이 칩으로 끝나면 그 칩 색의 상자로 표시됩니다.

## 참고

- 웹 문서의 주소는 번호로 정해집니다. 페이지는 장 번호(`T 3` → `t-3.html`, `부록 1` → `appendix-1.html`), 페이지 안의 위치는 파트·장·절·조항 번호(`T 3.2.1` → `t-3.html#t-3-2-1`), 그림은 파일 이름(`images/aero.png`)입니다.
- 번호는 빌드할 때마다 원문에서 다시 매깁니다. 조항을 옮기면 그 조항과 뒤따르는 조항의 주소가 새 번호로 바뀌고, 문서 안의 참조(`\ref{…}`), 목차, 검색, 미리보기도 함께 따라갑니다. 문서 밖에 저장된 링크는 바뀌지 않으므로, 옛 번호 자리에 온 다른 조항을 가리키게 됩니다.
- 웹 문서의 검색 인덱스는 VitePress가 페이지를 동시에 색인해서, 내용이 같아도 빌드마다 항목 순서와 파일 이름이 달라집니다.
