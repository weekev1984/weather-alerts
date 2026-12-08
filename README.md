# Rental alerts

Checks the main UK rental sites every morning for new lets in **Inverkeithing,
Rosyth, North Queensferry and South Queensferry** at **£800 pcm or less**, and
sends a push notification to your phone (via [ntfy](https://ntfy.sh)) for each
new advert. Tap the notification to open the advert.

## How it works

1. Every morning (about 07:20 UK time) GitHub runs `check_rentals.py` for free.
2. For each town it opens the search page on Rightmove, Zoopla, OnTheMarket,
   OpenRent, Citylets, SpareRoom and Gumtree, and notes every advert listed there.
3. Any advert it hasn't seen before is opened to check the rent, the town
   and the "available from" date. Ads over budget, let agreed or in another
   town are skipped. You get one notification per new advert, showing the
   rent and availability date.
4. Seen adverts are remembered in `state.json`, so you're only told once.

**First run:** adverts that are already listed are noted without
notifications. You get one "Rental alerts are set up" message showing which
sites worked. After that, you're only told about new adverts.

**Sites that block it:** some sites (Zoopla especially) block automated
checks. If a site fails 3 days running you get one notification telling you,
and another when it starts working again. As a backup, set up that site's own
email alerts. Every Monday you also get a short "still watching" check-in.

## Setup (about 5 minutes)

1. **Phone:** in the ntfy app tap **+** and subscribe to a new topic with a
   hard-to-guess name, e.g. `kev-rentals-8h3kq2`. Keep it separate from your
   weather topic so the two don't mix.
2. **GitHub:** create a new repository (private is fine) and upload these files.
3. In the repo go to **Settings → Secrets and variables → Actions → Secrets →
   New repository secret**: name `NTFY_TOPIC`, value your topic name.
4. Go to **Actions → Check rentals → Run workflow**, tick "Also send a test
   notification" and run it. You should get the test message and then the
   "set up" message within a few minutes.

## Changing the search

Under **Settings → Secrets and variables → Actions → Variables** (all optional):

| Variable | Default | What it does |
|---|---|---|
| `MAX_RENT` | `800` | Highest monthly rent to alert on |
| `TOWNS` | `Inverkeithing,Rosyth,North Queensferry,South Queensferry` | Towns to search |
| `SITES` | all | e.g. `rightmove,openrent,citylets` to check only those |

To add another site or a letting agent's own website, or to replace a
built-in search that stops working, paste the search page's address into
`extra_searches.txt` (instructions are in the file).

To check twice a day, change the `cron` line in
`.github/workflows/check-rentals.yml` to `"17 7,17 * * *"`.

## Notes

- **Timing for a September move:** most landlords advertise 4–8 weeks before
  a property is free, so September lets mostly appear from about June to
  August. Before then most alerts will be for earlier move-in dates. The
  notification shows the "available from" date when the advert gives it.
- **Rooms vs whole flats:** SpareRoom and Gumtree include rooms in shared
  flats, which are often well under £800. Remove them with the `SITES`
  variable if you only want whole properties.
- **Not covered by default:** S1homes and Lettingweb. Most of their adverts
  also appear on Citylets, Rightmove or Zoopla, but you can add them through
  `extra_searches.txt`.
- **ntfy:** anyone who guesses the topic name can read it, so choose a random
  one. ntfy.sh keeps messages for 12 hours.
- **If runs stop:** GitHub pauses scheduled jobs after 60 days without repo
  activity. This repo saves `state.json` every run, so that shouldn't happen.
  If daily runs ever get skipped, use the same cron-job.org trigger as your
  weather-alerts repo, pointed at `check-rentals.yml`.
- **Testing locally:** `DRY_RUN=1 python check_rentals.py` prints the
  notifications it would send. Unit tests: `python -m unittest discover -s tests`.
