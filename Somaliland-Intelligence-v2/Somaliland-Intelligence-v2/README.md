# Somaliland Intelligence v2

A self-updating website that collects news on Somaliland's **international relations**, **geopolitics and security** and **economy and trade**. It scores each partner relationship, maps the network and includes a scenario simulator.

It uses the same setup as the Somaliland–UAE–Israel relations site, widened to all of Somaliland's partners: Ethiopia, UAE, Israel, US, UK, Taiwan, Somalia, Türkiye, Egypt, Djibouti, Kenya, Saudi Arabia, China, the AU, the UN and more.

It needs no paid data, no API keys and no approval from any third party. It runs on GitHub, with Netlify or GitHub Pages hosting the site.

## What's on the site

1. **Network map.** Somaliland sits at the centre, linked to each partner.
   - Line thickness and colour show how strong the relationship index is and whether it's cooperative or strained.
   - Circle size shows how much news there is about that partner.
   - Click a partner to see its stories.
2. **Relationship tracker.** A sortable table with each partner's index from −100 to +100, its index for the last 90 days only, its story count and its latest story.
3. **Scenario simulator.** Runs 2,000 Monte Carlo paths.
   - 9 drivers: US openness, Israeli engagement, UAE appetite, Ethiopia sea-access push, pressure from Mogadishu and its allies, the Houthi threat, investor confidence, wider partner engagement and internal cohesion.
   - 7 presets.
   - It shows the chance of 9 events and the projected index for Israel, UAE, Ethiopia, the US and Somalia.
   - All weights are listed on the page under "Model assumptions".
4. **News monitor.** Lets you:
   - search
   - pick a period or custom dates
   - filter by category, partner, topic, event type, source and language
   - sort by newest, most reported, most cooperative or most conflictual
   It also has a weekly chart, a source-health panel and an RSS feed (`data/feed.xml`).

Filtered views are saved in the address, so you can share a link that opens already filtered, for example `#actor=Ethiopia&days=90`.

## How the scraper works

Every 6 hours, the GitHub Action runs `scraper/scraper.py`. It:

1. Reads about 50 free feeds:
   - Google News searches in English, Arabic, French and Turkish
   - Bing News
   - GDELT, a free global news database
   - Somaliland and Horn of Africa outlets
2. Keeps only stories that mention Somaliland or its main towns.
3. Tags each story's categories, partners, topics and event types: recognition, diplomatic, military, economic, condemnation or threat.
4. Scores each story's **tone** from −10 (conflict) to +10 (cooperation) using a keyword list.
   - Outside-pressure rule: when Somalia, the AU, Egypt, Türkiye, Saudi Arabia, China, the Arab League or the Houthis condemn or threaten, the score counts against *their* relationship with Somaliland, not against the partner they criticised.
5. Merges duplicate reports of the same story into one entry.
6. Adds the hand-checked milestones in `scraper/seed.json`. These always keep their checked scores.

## Deploy

### 1. Put the files on GitHub

1. Create a new repository, for example `hayiinle1-tech/Somaliland-Intelligence-v2`.
2. Upload every file in this folder, including the hidden `.github` folder, `.nojekyll` and `netlify.toml`.
   - If the `.github` folder doesn't upload, create `.github/workflows/update.yml` by hand with **Add file → Create new file** and paste in its contents.
3. Allow the workflow to save its results: go to **Settings → Actions → General → Workflow permissions**, choose **Read and write permissions**, then click **Save**.
4. Run the first collection: go to **Actions → Update Somaliland news → Run workflow**, tick **backfill**, then click **Run workflow**. It takes 2 to 4 minutes.

### 2a. Host on Netlify (same as your Somaliland–UAE–Israel site)

1. On Netlify, choose **Add new site → Import an existing project → GitHub**, then pick the repository.
2. Leave the build command empty and set the publish directory to `.` (`netlify.toml` already sets both). Click **Deploy**.
3. Optionally, go to **Site configuration → Change site name** and rename the site, for example `somaliland-intelligence-v2`.

Netlify redeploys automatically each time the workflow commits new data.

### 2b. Or host on GitHub Pages

Go to **Settings → Pages**, set Source to **Deploy from a branch**, choose **main** and **/ (root)**, then click **Save**.

## Customise

- **Sources and searches:** `scraper/sources.json`
- **Categories, partners, topics, tone words and the outside-pressure list:** `scraper/classify.py`
- **Checked milestones:** `scraper/seed.json`. Add events in the same shape, with a score for each partner.
- **Simulator drivers, presets and weights:** the `DRV`, `PRE` and `EQ` blocks in `index.html`
- **How often it runs:** the `cron` line in `.github/workflows/update.yml`

## Limits

- Keyword scoring misreads some headlines, so treat the index as a trend signal, not a measurement.
- The simulator's weights are stated assumptions for exploring scenarios, not a forecast.
- Some outlet feeds block automated readers at times. Any source that fails is skipped and shows in the **Source health** panel.
- The page records the positions of Somaliland, Somalia and others without taking a side.

Built by Hayiinle Solutions · Together Better Tomorrow
