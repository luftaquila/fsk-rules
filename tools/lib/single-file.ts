import { mkdirSync, readdirSync, readFileSync, writeFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { gzipSync } from "node:zlib";
import { build } from "vite";

/** The site and its PDF as one HTML file that also opens from disk. */

const PDF_ID = "single-file-pdf";

// Kept as source text for the generated theme. From disk the router can neither load a page file nor
// change the path, so its hooks show the pages the file holds, and the address has only the anchor.
export const singleFileScript = (owners: Record<string, string>) =>
  `
import {createApp,markRaw,nextTick,onMounted} from 'vue';
const owners=${JSON.stringify(owners)};` +
  String.raw`
let visit,pdfReady,openAddress=()=>onMounted(()=>{visit();pdfReady=openPdf()});
// The page and anchor a link of the site leads to; null for any other link.
function destination(href){
  const url=new URL(href,location.href);
  if(url.origin!==location.origin)return null;
  let id;
  try{id=decodeURIComponent(url.hash.slice(1))}catch{return null}
  if(url.pathname===location.pathname)return Object.hasOwn(owners,id)?{slug:owners[id],id}:null;
  const slug=url.pathname==='/'?'index':/^\/([^/]+)\.html$/.exec(url.pathname)?.[1];
  return slug&&Object.hasOwn(window.__pages,slug)?{slug,id:id||(slug==='index'?'document-title':slug)}:null;
}
function singleFile(router,siteData){
  const pages=window.__pages,route=router.route;
  let shown,run=0,started=false;
  const set=(slug)=>{
    shown=slug;
    route.path=slug==='index'?'/':'/'+slug+'.html';
    route.component=markRaw(pages[slug].default);
    route.data=markRaw(pages[slug].__pageData);
  };
  const show=async({slug,id},top)=>{
    const current=++run;
    if(slug!==shown){set(slug);await nextTick()}
    // After the browser's own jump on load, and after the search box releases the scroll.
    if(document.readyState!=='complete')await new Promise((done)=>window.addEventListener('load',done,{once:true}));
    await new Promise((done)=>requestAnimationFrame(()=>requestAnimationFrame(done)));
    if(current!==run)return;
    // A page's own link leads to its top, as on the site.
    const target=id===slug||slug==='index'?null:document.getElementById(id);
    window.scrollTo(0,top??(target?scrollY+target.getBoundingClientRect().top-siteData.value.scrollOffset+parseInt(getComputedStyle(target).paddingTop,10):0));
    // The outline marks its place on scroll only.
    window.dispatchEvent(new Event('scroll'));
  };
  const keepScroll=()=>history.replaceState({...history.state,scrollPosition:scrollY},'');
  const go=(to)=>{
    keepScroll();
    history.pushState({},'','#'+encodeURIComponent(to.id));
    show(to);
  };
  visit=()=>show(destination(location.href)??{slug:'index'},history.state?.scrollPosition);
  history.scrollRestoration='manual';
  // Kept whenever scrolling stops, as a page being left can no longer save it.
  let stopped;
  window.addEventListener('scroll',()=>{clearTimeout(stopped);stopped=setTimeout(keepScroll,200)});
  // An address typed by hand; the router has a state for every other change.
  window.addEventListener('hashchange',()=>{if(history.state===null)visit()});
  // The first call is the router's own start.
  router.onBeforeRouteChange=(href)=>{
    const to=started&&destination(href);
    started=true;
    if(to)go(to);
    return false;
  };
  router.onBeforePageLoad=()=>{visit();return false};
  navigate=(link)=>{
    const to=destination(link.href);
    if(!to||(to.slug===shown&&to.id!==to.slug))return false;
    go(to);
    return true;
  };
  set('index');
  // Every PDF button takes its link from the site data.
  openPdf=async()=>{
    const held=document.getElementById('${PDF_ID}');
    const {body}=await fetch('data:application/gzip;base64,'+held.textContent);
    held.remove();
    const headers={'content-type':'application/pdf'};
    const link=URL.createObjectURL(await new Response(body.pipeThrough(new DecompressionStream('gzip')),{headers}).blob());
    const {themeConfig}=siteData.value;
    siteData.value={...siteData.value,themeConfig:{...themeConfig,socialLinks:themeConfig.socialLinks.map((item)=>({...item,link}))}};
    return link;
  };
  // For the previews: the target's page as a document.
  const documents=new Map();
  return async(url)=>{
    const slug=destination(url)?.slug;
    if(slug&&!documents.has(slug)){
      const box=document.createElement('div'),app=createApp(pages[slug].default);
      app.mount(box);
      const page=document.implementation.createHTMLDocument();
      page.body.innerHTML=box.innerHTML;
      app.unmount();
      documents.set(slug,page);
    }
    return documents.get(slug)??null;
  };
}
let navigate=()=>false,openPdf;
if(typeof window!=='undefined'){
  const linkOf=(e)=>e.target instanceof Element?e.target.closest('a[href]'):null;
  // VitePress writes /t-3.html#t-3-1, which no new tab could open; #t-3-1 opens this file there.
  const localize=(e)=>{
    const link=linkOf(e),to=link&&new URL(link.href).pathname!==location.pathname&&destination(link.href);
    if(to)link.setAttribute('href','#'+encodeURIComponent(to.id));
  };
  for(const type of ['pointerover','pointerdown','focusin'])window.addEventListener(type,localize,true);
  // Added before the router's own listener, which skips a click handled here.
  window.addEventListener('click',(e)=>{
    if(e.button!==0||e.ctrlKey||e.shiftKey||e.altKey||e.metaKey)return;
    const link=linkOf(e);
    // The outline and heading anchors stay in the page. The link to the top has no anchor to keep.
    if(!link||link.matches('.outline-link,.header-anchor'))return;
    // Pressed before the PDF is unpacked.
    if(link.getAttribute('href')==='/rules.pdf'){
      e.preventDefault();
      // The button is a new element by then.
      pdfReady?.then((href)=>Object.assign(document.createElement('a'),{href,target:'_blank',rel:'noopener'}).click());
      return;
    }
    if(link.matches('.top-link')||navigate(link))e.preventDefault();
  },true);
}
`;

const MIME: Record<string, string> = { webp: "webp", png: "png", jpg: "jpeg", jpeg: "jpeg" };

/** Inlines a built site (base /) and its PDF into a single HTML file. */
export async function writeSingleFile(site: string, pdf: string, output: string) {
  // t-3.md.<hash>.js; the .lean.js beside it has no text.
  const files = readdirSync(join(site, "assets")).filter((f) => /^[\w-]+\.md\.[\w-]+\.js$/.test(f));
  const slug = (file: string) => file.slice(0, file.indexOf(".md."));
  const pages =
    files.map((f, i) => `import * as page${i} from "/assets/${f}";`).join("") +
    `window.__pages={${files.map((f, i) => `${JSON.stringify(slug(f))}:page${i}`).join(",")}};`;
  // The search box imports page files for its excerpts.
  const importMap = JSON.stringify({
    imports: Object.fromEntries(
      files.map((f) => [`/assets/${f}`, `data:text/javascript,export default window.__pages["${slug(f)}"].default`]),
    ),
  });
  const result = await build({
    root: site,
    configFile: false,
    publicDir: false,
    logLevel: "warn",
    build: {
      write: false,
      assetsInlineLimit: () => true,
      modulePreload: false,
      cssCodeSplit: false,
      chunkSizeWarningLimit: Infinity,
      rollupOptions: {
        input: join(site, "index.html"),
        // Vue tells a lazily loaded component by the module's toStringTag.
        output: { inlineDynamicImports: true, generatedCode: { symbols: true } },
      },
    },
    plugins: [
      {
        name: "single-file",
        enforce: "pre",
        transform: (code, id) =>
          // The pages hold their images as text, which Vite does not inline.
          /\.md\.[\w-]+\.js$/.test(id)
            ? code.replace(/\/images\/([^"'\\?]+\.(webp|png|jpe?g))/gi, (_, name, type) =>
                `data:image/${MIME[type.toLowerCase()]};base64,${readFileSync(join(site, "images", name)).toString("base64")}`)
            : // Every browser with import maps reads woff2.
              id.endsWith(".css")
              ? code.replace(/,\s*url\([^)]*\.(?:woff|ttf)\)\s*format\("(?:woff|truetype)"\)/g, "")
              : undefined,
        transformIndexHtml: {
          order: "pre",
          handler: (html) =>
            html
              // The bundle holds these scripts already.
              .replace(/<link rel="modulepreload"[^>]*>/g, "")
              .replace("<head>", () => `<head><script type="importmap">${importMap}</script><script type="module">${pages}</script>`),
        },
      },
    ],
  });
  if (!("output" in result)) throw new Error("단일 HTML 빌드 결과가 하나가 아닙니다");
  let html = "";
  const inline: [tag: RegExp, end: string, element: string][] = [];
  for (const file of result.output) {
    const name = file.fileName.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
    if (file.type === "chunk") {
      // Vite fills this mark in only when it writes separate files.
      const code = file.code.replaceAll("__VITE_PRELOAD__", "void 0").replaceAll("</script", "<\\/script");
      inline.push([new RegExp(`<script type="module"[^>]* src="/${name}"></script>`), "</body>", `<script type="module">${code}</script>`]);
    } else if (file.fileName === "index.html") html = String(file.source);
    else if (file.fileName.endsWith(".css"))
      inline.push([new RegExp(`<link rel="stylesheet"[^>]* href="/${name}">`), "</head>", `<style>${file.source}</style>`]);
    else throw new Error(`단일 HTML에 넣지 못한 파일: ${file.fileName}`);
  }
  for (const [tag, end, element] of inline) {
    if (!tag.test(html) || !html.includes(end)) throw new Error(`단일 HTML에 넣을 자리가 없습니다: ${tag}`);
    html = html.replace(tag, "");
    const at = html.lastIndexOf(end);
    html = html.slice(0, at) + element + html.slice(at);
  }
  const at = html.lastIndexOf("</body>");
  const packed = gzipSync(readFileSync(pdf), { level: 9 }).toString("base64");
  html = html.slice(0, at) + `<script type="application/gzip" id="${PDF_ID}">${packed}</script>` + html.slice(at);
  mkdirSync(dirname(output), { recursive: true });
  writeFileSync(output, html);
}
