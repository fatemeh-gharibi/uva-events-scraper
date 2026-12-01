# UVA Events Scraper

A Python script that collects events from the University of Virginia public events calendar (Trumba RSS feed) and saves them to an Excel file.

## What it extracts

For each event:

| Column | Description |
|---|---|
| Event Name | Title of the event |
| Location | Venue (`Online` for virtual events, `UVA Campus` if none is listed) |
| Start Date / End Date | e.g. `Tuesday, December 2, 2026`; ongoing events show `Ongoing Now` as the start |
| Start Time / End Time | e.g. `6:30pm` / `8pm` |
| Picture | Image URL, or `No Image` |
| URL | Link to the event page |

## Installation

Requires Python 3.9+.

```bash
pip install -r requirements.txt
```

## Usage

```bash
python uvaresult.py
```

The file `UVA_FINAL_PERFECT.xlsx` is saved to your Desktop (or to the current folder if no Desktop folder exists).

## How it works

1. Downloads the RSS feed from `https://www.trumba.com/calendars/university-of-virginia-events.rss`.
2. Parses each `<item>` with BeautifulSoup.
3. Splits the event description into lines and uses regular expressions to find dates, times and the location.
4. Writes all events to an Excel file with pandas.

## Notes

- Parsing depends on the feed's current text format; if Trumba changes it, the regular expressions may need updating.
- Data comes from UVA's public calendar feed. Use it responsibly.
