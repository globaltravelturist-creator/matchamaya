# Matcha Maya — bilingual review blog

**Review branch only. This is not a deployed website.** The root of this repository has not been published, and the static review build in `site/` contains a noindex/nofollow guard and a disallow-all robots file. Do not remove those or deploy until user approval and editorial checks.

The source of truth is `translations/source-manifest.csv`, containing 210 distinct original URLs and two associated translated draft paths, not the earlier duplicated GitHub archive file count. This output includes 420 article pages, Spanish and Brazilian Portuguese landing pages, a language selector, two About pages and two simple caffeine-estimation calculators.

## Build locally (free)

```sh
python -m pip install -r requirements-blog.txt
python tools/build_blog.py --repo . --out site --assets blog-assets
python tools/check_blog.py --site site
python -m http.server 8000 --directory site
```

Open `http://localhost:8000/`. The generated static pages can also be opened offline after extracting the full preview archive. Search and locale switching have no paid API or external backend.

## Content and editorial safeguards

- The generated review site reads the 420 bilingual **machine-assisted drafts**. Each article links to the original English source and carries an editorial-review notice and relevant QA flag count.
- The article DOM is sanitized for safe preview; imported scripts, interactive widgets, styles and dangerous attributes are not executed. Original translation files are unchanged. The calculator is a new simple range estimate based on the original article's illustrative 30–35 mg per gram, not a restoration of the original dynamic widget or medical advice.
- Links and images retain their source references where supported. External URL availability and image rights are not certified. All article sources and review flags are tracked in the manifest. The original archives remain separate.
- Static per-article metadata and locale alternatives are generated. This preview does not invent a production URL or public sitemap; configure the real canonical base and production sitemap only after final domain and publication approval.

## Prior to publishing

Resolve numerical, negation, factual, disclosure and language-quality review flags. Verify links, image rights and localized interactive behavior. Rebuild and rerun checks after any draft modifications. Confirm final hosting and production base URL. No publishing workflow is included in this branch.

## Sitemap and indexing guard

See [SEO-SITEMAP.md](SEO-SITEMAP.md) for the Google-aligned release sitemap generator and [readiness report](seo/sitemap-readiness.json). All 427 current review routes remain noindex, and this branch deliberately does not supply a live sitemap.xml.
