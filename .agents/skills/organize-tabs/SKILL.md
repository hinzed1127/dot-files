---
name: organize-tabs
description: "Reorganize the \"#links\" browser-tab list in a daily note into sensible categories with cleaned-up titles"
---

Expected argument: `<daily note file>`.

In my daily notes files, I keep a markdown list of all my browser tabs currently open, all under a top-level h2 element titled "#links". Organize this list into more sensible categories than the current H3s. Feel free to rename any of the link titles, as well, but only if they are too lengthy or could clearly be more descriptive based on the the full URL contents. Save your results in the same file, overwriting it.

A few additional rules:

- The h3s correspond to my browser spaces (currently Work, Personal, and Code). If any of those headings aren't included, it's because they were empty to start. If other h3s appear, they're spaces too: keep them as top-level headings alongside the rest. Even though I've tried to have links start out in the right top-level organizational headings, feel free to move and nest links under different headings as you see fit. For example, I will oftentimes open various tech and programming links in my Personal space, but a more appropriate organization of links would place them under the Code header.
  - One notable exception to moving links under different top-level headings: keep any Github links that start with "https://github.com/newjersey" under the "Work" header.
- You can nest headers further (i.e. h4 elements under the top 3 h3 elements. maybe h5 elements, but that seems like it would be a rare situation)
- For any URLs belong to any of the following domains, Prepend the link titles with the designated title (e.g. "https://google -> Google Search | " means if the link url starts with "https://google.com", the link title should begin with "Google Search | "):
  - https://github.com -> Github |
  - https://dev.azure.com/NJInnovation -> ADO |
  - https://news.ycombinator.com -> Hacker News |
  - https://docs.google.com -> Google Doc |
- For any URLs that include "substack.com", e.g. https://some-newsletter-name.substack.com/some-article, append "(Substack)" to the end of the link title
- If there are any other similar categorical labels like the aforementioned ones (Github, ADO, Hacker News, Google Doc, Substack, etc), feel free to update the matching URL titles in similar ways
- Instagram tabs usually don't have page titles that are really descriptive. Do what you can go improve these, either via the rest of the url or other ways to examine the link like quickly grabbing the metadata or fetching the page to examine it
- I use Freedom, a screen time app that helps block distracting websites when it's on. A side effect of this is it prepends any blocked sites with `https://blocked.freedom.to/?url=` before the original URL. Strip that out and include a title for the original URL if you're able.

The tabs are in this file:
