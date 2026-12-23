// The site and its PDF as one HTML file that also opens from disk.
import { readdirSync, readFileSync, writeFileSync } from "node:fs";
import { join } from "node:path";
import { gzipSync } from "node:zlib";
import { build } from "vite";

const PDF_ID = "single-file-pdf";

// Kept as source text for the generated theme. From disk the router can neither load a page file nor
// change the path, so its hooks show the pages the file holds, and the address has only the anchor.
export const singleFileScript = (owners: Record<string, string>, pdfLink: string) =>
  `
import {createApp,markRaw,nextTick,onMounted} from 'vue';
import {getScrollOffset} from 'vitepress';
const owners=${JSON.stringify(owners)},pdfLink=${JSON.stringify(pdfLink)};` +
  String.raw`
// singleFile sets start and navigate, and start sets pdfReady.
let start,navigate=()=>false,pdfReady;
const startSingleFile=()=>onMounted(()=>start());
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
  let shown,run=0;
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
    // A page's own link leads to its top, any other to where the router's scrollTo would.
    const target=id===slug||slug==='index'?null:document.getElementById(id);
    window.scrollTo(0,top??(target?scrollY+target.getBoundingClientRect().top-getScrollOffset()+parseInt(getComputedStyle(target).paddingTop,10):0));
    // The outline marks its place on scroll only.
    window.dispatchEvent(new Event('scroll'));
  };
  const keepScroll=()=>history.replaceState({...history.state,scrollPosition:scrollY},'');
  const go=(to)=>{
    keepScroll();
    history.pushState({},'','#'+encodeURIComponent(to.id));
    show(to);
  };
  const visit=()=>show(destination(location.href)??{slug:'index'},history.state?.scrollPosition);
  history.scrollRestoration='manual';
  // Saved whenever scrolling stops: on Back the address has already changed, and on reload it is too late.
  let stopped;
  window.addEventListener('scroll',()=>{clearTimeout(stopped);stopped=setTimeout(keepScroll,200)});
  // Only an address typed by hand arrives here without a state.
  window.addEventListener('hashchange',()=>{if(history.state===null)visit()});
  router.onBeforeRouteChange=(href)=>{
    // Before the first visit, this is the router's own start.
    const to=run&&destination(href);
    if(to)go(to);
    return false;
  };
  router.onBeforePageLoad=()=>{visit();return false};
  // Whether the click is dealt with here.
  navigate=({href})=>{
    const to=destination(href);
    // An anchor of no clause, such as the # of the link to the top, would replace the one that names the page.
    if(!to)return href.split('#')[0]===location.href.split('#')[0];
    // The router handles an anchor in the open page.
    if(to.slug===shown&&to.id!==to.slug)return false;
    go(to);
    return true;
  };
  // The file's HTML is the first page, so Vue must start from it.
  set('index');
  // Every PDF button takes its link from the site data.
  const openPdf=async()=>{
    const held=document.getElementById('${PDF_ID}');
    const {body}=await fetch('data:application/gzip;base64,'+held.textContent);
    held.remove();
    const headers={'content-type':'application/pdf'};
    const link=URL.createObjectURL(await new Response(body.pipeThrough(new DecompressionStream('gzip')),{headers}).blob());
    const {themeConfig}=siteData.value;
    siteData.value={...siteData.value,themeConfig:{...themeConfig,socialLinks:themeConfig.socialLinks.map((item)=>item.link===pdfLink?{...item,link}:item)}};
    return link;
  };
  start=()=>{visit();pdfReady=openPdf()};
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
    // The router scrolls to these, even to the page's own heading.
    if(!link||link.matches('.outline-link,.header-anchor'))return;
    // Pressed before the PDF is unpacked.
    if(link.getAttribute('href')===pdfLink){
      e.preventDefault();
      // Buttons are keyed by link, so this one is replaced by then.
      pdfReady?.then((href)=>Object.assign(document.createElement('a'),{href,target:'_blank',rel:'noopener'}).click());
      return;
    }
    if(navigate(link))e.preventDefault();
  },true);
}
`;

/** Inlines a built site (base /) and its PDF into a single HTML file. */
export async function writeSingleFile(site: string, pdf: string, output: string) {
  // t-3.md.<hash>.js; the .lean.js beside it has no text.
  const files = readdirSync(join(site, "assets")).filter((f) => /^[\w-]+\.md\.[\w-]+\.js$/.test(f));
  const slug = (file: string) => file.slice(0, file.indexOf(".md."));
  const pages =
    files.map((f, i) => `import * as page${i} from "/assets/${f}";`).join("") +
    `window.__pages={${files.map((f, i) => `${JSON.stringify(slug(f))}:page${i}`).join(",")}};`;
  // The search box imports page files by address for its excerpts; this leads it to the pages held here.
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
        // KaTeX also lists woff and ttf; every browser with import maps reads woff2.
        transform: (code, id) =>
          id.endsWith(".css")
            ? code.replace(/,\s*url\([^)]*\.(?:woff|ttf)\)\s*format\("(?:woff|truetype)"\)/g, "")
            : undefined,
        transformIndexHtml: {
          order: "pre",
          handler: (html) => ({
            // The bundle holds these scripts already.
            html: html.replace(/<link rel="modulepreload"[^>]*>/g, ""),
            tags: [
              { tag: "script", attrs: { type: "importmap" }, children: importMap },
              { tag: "script", attrs: { type: "module" }, children: pages },
            ],
          }),
        },
      },
    ],
  });
  if (!("output" in result)) throw new Error("단일 HTML 빌드 결과가 하나가 아닙니다");
  let html = "";
  let style = "";
  let script = "";
  for (const file of result.output) {
    if (file.type === "chunk") script += file.code;
    else if (file.fileName === "index.html") html = String(file.source);
    else if (file.fileName.endsWith(".css")) style += file.source;
    else throw new Error(`단일 HTML에 넣지 못한 파일: ${file.fileName}`);
  }
  const swap = (from: RegExp, to: string) => {
    if (!from.test(html)) throw new Error(`단일 HTML에 넣을 자리가 없습니다: ${from}`);
    html = html.replace(from, () => to);
  };
  const packed = gzipSync(readFileSync(pdf), { level: 9 }).toString("base64");
  swap(/<link rel="stylesheet"[^>]*>/, `<style>${style}</style>`);
  swap(/<script type="module"[^>]* src=[^>]*><\/script>/, "");
  // Last, so the first page shows while the rest is still being read.
  swap(
    /<\/body>/,
    `<script type="module">${script.replaceAll("</script", "<\\/script")}</script>` +
      `<script type="application/gzip" id="${PDF_ID}">${packed}</script></body>`,
  );
  writeFileSync(output, html);
}
