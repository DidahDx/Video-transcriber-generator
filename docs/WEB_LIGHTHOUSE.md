# Web Lighthouse review

Measured on 14 December 2026 against the local loopback server using Lighthouse 13.8.0 and headless Chrome 158. Each row compares one cold navigation before and one after the change under the same Lighthouse profile. LCP is Largest Contentful Paint and CLS is Cumulative Layout Shift. These are lab measurements of page startup. They cover neither transcription speed nor interactive accessibility conformance. [Chrome Lighthouse methodology](https://developer.chrome.com/docs/lighthouse/overview/), [Web Vitals](https://web.dev/articles/vitals)

| Route and profile | Performance | Accessibility | Best practices | SEO | LCP | CLS |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Transcribe, mobile | 93 → 100 | 100 → 100 | 100 → 100 | 90 → 100 | 2.3 s → 0.9 s | 0.113 → 0.005 |
| Saved results, mobile | 94 → 100 | 100 → 100 | 100 → 100 | 90 → 100 | 2.3 s → 0.9 s | 0.084 → 0.035 |
| Guide, mobile | 96 → 100 | 100 → 100 | 100 → 100 | 90 → 100 | 2.3 s → 0.9 s | 0.024 → 0 |
| Transcribe, desktop | 100 → 100 | 100 → 100 | 100 → 100 | 90 → 100 | 0.5 s → 0.2 s | 0.056 → 0.005 |

All four runs dropped from 316 KiB to 144 KiB in Lighthouse's total-byte measure. The additional Agentic Browsing category reached 100 in all four reruns.

## Findings and fixes

- **Blocking fonts.** The 221 KiB font stylesheet embedded five WOFF2 files twice. The browser now fetches the original licensed fonts as individual same-origin files when CSS uses them. The primary stylesheet declares the faces and preserves system fallbacks for other scripts. Lighthouse's estimated mobile render-blocking savings fell from 1,450–1,470 ms to 100–120 ms. [Web font loading](https://web.dev/learn/performance/optimize-web-fonts), [Chrome render-blocking insight](https://developer.chrome.com/docs/performance/insights/render-blocking)
- **Startup layout shift.** The server already sent the active screen and bootstrap data. Removing the visible startup placeholder from initial rendering keeps the content from moving when the form becomes ready. Recovery messages still appear when startup or job reconnection fails.
- **Repeat navigation.** CSS, JavaScript and fonts use content-versioned URLs and private immutable caching. The server snapshots the files at launch so a cached URL identifies the same bytes throughout the session. HTML and private API responses still use `no-store`. A Chrome check measured zero static bytes transferred when navigating from Transcribe to Saved results and Guide in the same browser context. [MDN HTTP caching](https://developer.mozilla.org/en-US/docs/Web/HTTP/Guides/Caching)
- **Page metadata and labeling.** Each route now sends a distinct title, description, and current-navigation marker with its first HTML response. The file input exposes its upload hint as an accessible description. SEO measurements describe the markup of the loopback pages. [Google guidance on page descriptions](https://developers.google.com/search/docs/appearance/snippet)

Lighthouse still reports about 12 KiB of potential HTML compression savings and 3 KiB of potential JavaScript minification savings. The HTML carries session configuration and stays uncompressed. The CSS that styles the first paint and the JavaScript module graph still appear in the dependency diagnostics. The Guide also has about 11 KiB of unused CSS on its initial view because it shares styles with the interactive screens. [Chrome document request latency](https://developer.chrome.com/docs/performance/insights/document-latency)

## Reproduce locally

Start the [web launcher](WEB_SETUP.md) and use the printed address. Run one audit at a time with no active transcription jobs. The outputs below go to the ignored test-results directory.

```sh
mkdir -p test-results/lighthouse
npx --yes lighthouse@13.8.0 http://127.0.0.1:8765/ \
  --chrome-flags=--headless --output=json --output=html \
  --output-path=test-results/lighthouse/start-mobile
```

Use `/saved` and `/guide` with separate output paths for the other mobile audits. Add `--preset=desktop` and use a separate output path for desktop. Check the console and confirm the form becomes usable before comparing a report. [Lighthouse CLI](https://github.com/GoogleChrome/lighthouse#using-the-node-cli)
