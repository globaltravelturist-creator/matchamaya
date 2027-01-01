# Matcha Maya: sitemap and Google ranking-update readiness

**Review only — nothing submitted to Google Search Console or deployed.**

Google's official dashboard records the December 2026 spam update as completed December 9 and identifies the December 2026 core update and preannounced January 2027 core update. These updates do not impose a new sitemap tag. A sitemap helps Google discover preferred URLs; it does not guarantee crawling, indexing or ranking, and it cannot substitute for content quality or policy compliance.

Sources (checked December 31, 2026):
- December spam update: https://status.search.google.com/incidents/heo3hA3QQ3rnMjqxFW5z
- December core update: https://status.search.google.com/incidents/AXrqxXXdtSjj3672ux7X
- January core update announcement: https://status.search.google.com/incidents/fU879N8NogSGvAqh2dqp
- Core update guidance: https://developers.google.com/search/docs/ranking/core-updates
- Spam policies: https://developers.google.com/search/docs/essentials/spam-policies
- AI content guidance: https://developers.google.com/search/docs/fundamentals/using-gen-ai-content
- Sitemap requirements: https://developers.google.com/search/docs/crawling-indexing/sitemaps/build-sitemap
- Internationalization: https://developers.google.com/search/docs/specialty/international/localized-versions

## What is implemented

- 427 candidate routes inventoried, 420 localized article routes derived from 210 canonical originals.
- Review pages are excluded while they remain noindex, while no verified production canonical base exists, and while editorial approval is pending. Numeric, semantic and interactive review indicators are recorded separately.
- A production generator rejects duplicate URLs, noindex pages, unreviewed entries, crawl-blocked review builds, missing titles/descriptions and non-self-canonical URLs.
- Absolute HTTPS URLs, self-referencing reciprocal ES and pt-BR language alternates and original-source pairing are required. A language selector can be an x-default entry if approved and reciprocal.
- XML is UTF-8, escaped, namespace-correct and size-checked. No fabricated freshness, changefreq or priority fields. Optional lastmod is accepted only with documented significant-change verification.
- The review generator **never** publishes, modifies robots.txt, changes indexing directives, or contacts Search Console. The production generator only emits a local file after passing strict eligibility checks.

## Current situation

All 427 review pages have noindex. The current eligible URL count is **zero** and there is no active sitemap.xml to submit. A premature sitemap including those pages would contradict their review status. The build's public GitHub repository is not a live GitHub Pages site.

Automated translation flags are not proof of errors or compliance. Before approval, verify actual value for Spanish and Brazilian Portuguese readers, accurate facts and numbers, clear AI/fictional disclosures, image rights, source attribution, internal/external links, and interactive behavior. A mass translation that offers little meaningful value can run into scaled-content abuse policies. Never imply that a translated AI-persona story is a real personal visit. Pay particular attention to health, caffeine and financial information.

## Commands

Generate the review inventory (no public XML):

```sh
python tools/build_sitemap.py --site site --repo . --out seo
python tools/test_sitemap.py
```

The review worksheet is `seo/indexing-approval.csv`. When, and only when, the real production base URL and editorial/rights review are approved, prepare a separate production build whose approved pages have absolute canonical/hreflang tags and are indexable. Set the worksheet's approval fields truthfully. Then generate the actual sitemap locally:

```sh
python tools/build_sitemap.py --site production-build --repo . --out production-build \
  --production-base 'https://your-confirmed-host/your-project/' \
  --approvals seo/approved-production-routes.csv
```

The base URL above is a placeholder, not the verified Matcha Maya URL. The generator will refuse review output, a placeholder domain, unapproved routes and invalid reciprocal language links. Validate deployed HTTP 200, canonical/indexing/robots signals and the final exact sitemap URL before submitting it. Submission and deployment remain separate user-approved steps.
