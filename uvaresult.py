import os
import re
import sys

import pandas as pd
import requests
from bs4 import BeautifulSoup

RSS_URL = "https://www.trumba.com/calendars/university-of-virginia-events.rss"
HEADERS = {"User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko)"}

DAY = r"(?:Monday|Tuesday|Wednesday|Thursday|Friday|Saturday|Sunday)"
DATE_RE = re.compile(rf"({DAY},\s+[A-Z][a-z]+\.?\s+\d{{1,2}},\s+\d{{4}})")
ONGOING_RE = re.compile(rf"Ongoing through\s+{DATE_RE.pattern}", re.IGNORECASE)
# A single time like "6:30", "8pm", "10:00 a.m.", or "noon"
TIME_RE = re.compile(r"\b(noon|midnight|\d{1,2}(?::\d{2})?\s*(?:[ap]\.?m\.?)?)(?![\d,])", re.IGNORECASE)
MERIDIEM_RE = re.compile(r"([ap])\.?m\.?", re.IGNORECASE)

VIRTUAL_JUNK = ["zoom", "online", "virtual", "http", "mailto", "@", "teams.microsoft"]
LOCATION_LABELS = ("location", "where", "venue")


def html_lines(desc_html):
    """Split the description at <br> tags and return clean text lines."""
    chunks = re.split(r"<br\s*/?>", desc_html, flags=re.IGNORECASE)
    lines = []
    for chunk in chunks:
        text = BeautifulSoup(chunk, "html.parser").get_text(" ", strip=True)
        text = re.sub(r"\s+", " ", text.replace("\xa0", " ")).strip()
        if text:
            lines.append(text)
    return lines


def normalize_time(t):
    t = t.lower().replace(".", "").replace(" ", "")
    if t == "noon":
        return "12pm"
    if t == "midnight":
        return "12am"
    return t


def parse_times(date_line):
    """Return (start, end) from the date line. In '6:30 – 8pm' the start inherits 'pm'."""
    # Remove the dates first so their day numbers and years are not read as times
    text = DATE_RE.sub(" ", date_line)
    # "6 – 8pm": give the bare start number a ":00" so it is kept as a time
    text = re.sub(r"\b(\d{1,2})\s*(?=[–—-]\s*\d{1,2}(?::\d{2})?\s*[ap]\.?m)", r"\1:00 ", text)
    found = [normalize_time(m) for m in TIME_RE.findall(text)]
    # Keep only real times: those with am/pm, a colon, or noon/midnight
    found = [t for t in found if re.search(r"[ap]m|:", t)]
    if not found:
        return "N/A", "N/A"
    start = found[0]
    end = found[1] if len(found) > 1 else "N/A"
    if end != "N/A" and not MERIDIEM_RE.search(start):
        m = re.search(r"([ap]m)$", end)
        if m:
            start += m.group(1)
    return start, end


def parse_location(lines, raw_text):
    # 1) Look for a "Location: ..." line
    for line in lines:
        label, sep, value = line.partition(":")
        if sep and label.strip().lower() in LOCATION_LABELS:
            value = value.strip(" ,")
            if len(value) > 2 and not any(j in value.lower() for j in VIRTUAL_JUNK):
                return value
            if value:
                return "Online"
    # 2) Fallback: the original pattern on the full text
    matches = re.findall(
        r"LOCATION\s*:?\s*(.*?)(?=AUDIENCE|EVENT TYPE|COST|SPONSOR|TYPE OF EVENT|VIEW|$)",
        raw_text, re.IGNORECASE,
    )
    for cand in reversed(matches):
        cand = cand.strip(" ,:")
        if len(cand) > 2 and not any(j in cand.lower() for j in VIRTUAL_JUNK):
            return cand
    return "UVA Campus"


def parse_feed(content):
    soup = BeautifulSoup(content, "xml")
    events = []

    for item in soup.find_all("item"):
        title = item.title.get_text(strip=True) if item.title else "N/A"
        event_url = item.link.get_text(strip=True) if item.link else "N/A"

        desc_html = item.description.get_text() if item.description else ""
        lines = html_lines(desc_html)
        raw_text = " ".join(lines)

        # Dates: check "Ongoing through ..." first, otherwise use the dates in the text
        start_date, end_date = "N/A", "N/A"
        ongoing = ONGOING_RE.search(raw_text)
        if ongoing:
            start_date, end_date = "Ongoing Now", ongoing.group(1)
        else:
            all_dates = DATE_RE.findall(raw_text)
            if all_dates:
                start_date, end_date = all_dates[0], all_dates[-1]

        # Times: only from the line that holds the date, not the whole description
        date_line = next((l for l in lines if DATE_RE.search(l)), "")
        start_time, end_time = parse_times(date_line) if date_line else ("N/A", "N/A")

        location = parse_location(lines, raw_text)

        img_tag = BeautifulSoup(desc_html, "html.parser").find("img")
        pic = img_tag.get("src") if img_tag and img_tag.get("src") else "No Image"

        events.append({
            "Event Name": title,
            "Location": location,
            "Start Date": start_date,
            "End Date": end_date,
            "Start Time": start_time,
            "End Time": end_time,
            "Picture": pic,
            "URL": event_url,
        })
    return events


def scrape_uva_final_submission():
    try:
        resp = requests.get(RSS_URL, headers=HEADERS, timeout=15)
        resp.raise_for_status()
    except requests.RequestException as e:
        print(f"Could not download the feed: {e}", file=sys.stderr)
        return None

    events = parse_feed(resp.content)
    if not events:
        print("No events found in the feed.", file=sys.stderr)
        return None

    desktop = os.path.expanduser("~/Desktop")
    folder = desktop if os.path.isdir(desktop) else os.getcwd()
    path = os.path.join(folder, "UVA_FINAL_PERFECT.xlsx")
    pd.DataFrame(events).to_excel(path, index=False)
    print(f"Saved {len(events)} events to {path}")
    return path


if __name__ == "__main__":
    scrape_uva_final_submission()
