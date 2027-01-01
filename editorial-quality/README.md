# Editorial acceptance guard (review branch)
Read-only checks; it never rewrites or publishes content.

Before rendering **corrected translation source**, run:

    python editorial-quality/validate_content.py --source-root /path/to/reviewed/translations

For the static candidate:

    python editorial-quality/validate_content.py --site . --json /tmp/matcha-content-qa.json

For one sourced guide, provide its page-specific source pack:

    python editorial-quality/validate_content.py --site . --page es/articulos/example/index.html --source-pack /path/to/source-pack.json --type guide

Keep source packs private when they include unpublished material or source extracts. Do not publish raw source archives. Fix FAIL and examine REVIEW in context. Length and title thresholds are editorial recommendations, not ranking requirements. Source traceability must be reviewed against the actual extracts; a structural validator cannot establish fact accuracy, lived experience or complete native-language quality.

The encoding artifact was already present in the archived translated Markdown before HTML rendering; the review branch adds a **fail-closed pre-render source gate**, not an automatic guess at missing characters. Apply the independently saved, source-aligned repairs only to matching source slots or reconcile them against newer editorial work. The existing translation automations are not modified by this standalone review branch. Integrate this guard into a subsequent authorized build workflow after source QA; do not overwrite newer edits.
