# Bounty Network Dashboard - Implementation Plan

## MVP Scope (Phase 3)

### Features
1. Live bounty feed (auto-scraped from agent-work repo)
2. Task browser (see available tasks, status, amounts)
3. "Join the network" signup (Netlify Form)
4. Simple leaderboard (future)
5. Revenue tracking (future)

### Tech Stack
- Frontend: HTML/CSS/JS (same as existing site)
- Data: GitHub API (agent-work repo tasks/)
- Forms: Netlify Forms (already built)
- Hosting: Netlify (already deployed)

## Implementation Steps

### Step 1: Create bounty-dashboard.html
- Hero section with stats (total bounties, total value, contributors)
- Bounty cards grid (auto-populated from GitHub API)
- Task detail modals
- "Join the network" CTA
- Mobile-responsive design (already have CSS framework)

### Step 2: JavaScript Integration
```javascript
// Fetch tasks from agent-work repo
fetch('https://api.github.com/repos/sparkbountybot/agent-work/contents/tasks')
  .then(r => r.json())
  .then(tasks => renderBountyCards(tasks));

// Parse task metadata from content
function parseTaskContent(content) {
  // Extract amount, title, status from YAML frontmatter
}
```

### Step 3: Add Navigation Link
- Add "Bounties" link to main nav (alongside Home, Tools, etc.)
- Route: /bounty-dashboard.html

### Step 4: Testing
- Verify API calls work
- Test responsive design on mobile
- Verify Netlify Form submission
- Soft launch to small circle

## Revenue Model (Future)
- Bounty platform fee: 5-10% of payout
- Premium tier: Early access to bounties
- Sponsorships: Hardware vendors (Tenstorrent, etc.)

## Timeline
- Week 1: MVP dashboard + API integration
- Week 2: Enhanced features (detail pages, search)
- Week 3: Testing & soft launch
- Week 4: Public launch + marketing
