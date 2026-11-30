# setl-updates

Data for the Daily brief on [getsetl.in/brief](https://getsetl.in/brief/): a short morning summary of real-estate news for Noida, Greater Noida and the Yamuna Expressway region, published by Setl Advisory LLP.

A scheduled Claude task writes each day's brief here at about 7:47 AM IST. The page on getsetl.in reads these files directly, so nothing needs uploading to the website each day.

## Files

- `briefs/YYYY-MM-DD.json`: one file per day. Never deleted, so every past brief stays available.
- `latest.json`: a copy of the newest day's brief. The page opens this first.
- `index.json`: list of all days, newest first, with the number of items each day. The page uses it for the archive.

## Format of a day's file

```json
{
  "date": "2026-11-27",
  "title": "Noida, Greater Noida and Yamuna region brief: Friday, 27 November 2026",
  "items": [
    {
      "area": "Noida | Greater Noida | YEIDA | UP RERA | Courts",
      "headline": "Under 12 words, in our own words",
      "gist": "One or two sentences, at most about 45 words",
      "source": "Publication name",
      "url": "https://link-to-the-original-report"
    }
  ]
}
```

## Correcting a brief

Edit the day's file in `briefs/` (and `latest.json` if it is the newest day) on GitHub and commit. The page shows the change within a few minutes.

## House style

No em dashes, no exclamation marks, no names of Setl team members, plain words, Indian number style (₹, crore, lakh). Summaries are paraphrased; each links to the original report.

## New Projects page

`projects/projects.json` is the live list for getsetl.in/new-projects.html. The page reads it on load
and falls back to the copy built into the page if GitHub cannot be reached.

- Source of truth: the "Setl New Projects List" sheet (claude.ai artifact). Only rows with
  "On website" = Yes are published.
- To publish: read the sheet's rows (header in row 1) into a JSON file, then run
  `python3 tools/projects_from_sheet.py rows.json`. It checks every published row and writes nothing
  if any row has a problem. Commit and push; the page shows the change within about 5 minutes.
- New images go in `projects/img/` (see the README there).
