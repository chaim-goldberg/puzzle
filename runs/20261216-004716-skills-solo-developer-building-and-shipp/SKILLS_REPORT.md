# Skills kit: Solo developer building and shipping Music Mapper, a macOS app (Swift) with a Py

7 capabilities (yaml); 1 adapt, 4 install, 2 reference.

| Capability | Decision | Skill | License | Risk |
|---|---|---|---|---|
| Write tests first and keep them passing | **install** | mattpocock/skills:skills/engineering/tdd | MIT | low |
| Find the root cause of a bug before changing code | **install** | addyosmani/agent-skills:skills/debugging-and-error-recovery | MIT | medium |
| Turn commits into user-facing release notes | **reference** | ComposioHQ/awesome-claude-skills:changelog-generator | none | low |
| Test the companion web page in a real browser | **install** | anthropics/skills:skills/webapp-testing | Apache-2.0 | medium |
| Expose the music graph to agents as an MCP server | **install** | anthropics/skills:skills/mcp-builder | Apache-2.0 | medium |
| Draft the launch post and social copy | **adapt** | sergebulaev/linkedin-skills | MIT | medium |
| Make App Store screenshots with captions | **reference** | adamlyttleapps/claude-skill-aso-appstore-screenshots | MIT | medium |

## Per capability

### Write tests first and keep them passing -> install

Install it: mattpocock/skills:skills/engineering/tdd fits 0.88 (LLM 3/3, lexical 0.66); license MIT from repo LICENSE (GitHub); 348,563 stars on mattpocock/skills, risk low.

Install (Puzzle never runs these; read the skill first):

```bash
/plugin marketplace add mattpocock/skills
/plugin install <the plugin that contains skills/engineering/tdd>  (names are in mattpocock/skills/.claude-plugin/marketplace.json)
```

License: Keep the original copyright line and license text with the copied files.

Candidates: mattpocock/skills:skills/engineering/tdd (0.88); addyosmani/agent-skills:skills/test-driven-development (0.85); obra/superpowers:skills/test-driven-development (0.85); addyosmani/agent-skills:skills/constraint-driven-development (0.35); obra/superpowers:skills/finishing-a-development-branch (0.34)

### Find the root cause of a bug before changing code -> install

Install it: addyosmani/agent-skills:skills/debugging-and-error-recovery fits 0.86 (LLM 3/3, lexical 0.60); license MIT from repo LICENSE (GitHub); 125,087 stars on addyosmani/agent-skills, risk medium.

Install (Puzzle never runs these; read the skill first):

```bash
/plugin marketplace add addyosmani/agent-skills
/plugin install <the plugin that contains skills/debugging-and-error-recovery>  (names are in addyosmani/agent-skills/.claude-plugin/marketplace.json)
```

License: Keep the original copyright line and license text with the copied files.

Risks: installs packages

Candidates: addyosmani/agent-skills:skills/debugging-and-error-recovery (0.86); obra/superpowers:skills/systematic-debugging (0.86); mattpocock/skills:skills/engineering/diagnosing-bugs (0.75); obra/superpowers:skills/root-cause-tracing (0.61); addyosmani/agent-skills:skills/test-driven-development (0.55)

### Turn commits into user-facing release notes -> reference

Read it and write your own SKILL.md: ComposioHQ/awesome-claude-skills:changelog-generator fits 0.93 (LLM 3/3, lexical 0.79); license none from no LICENSE file (README claims are not a license); 81,721 stars on ComposioHQ/awesome-claude-skills, risk low. Its license does not allow copying it into your setup.

License: No license found: all rights reserved, so read only.

Candidates: ComposioHQ/awesome-claude-skills:changelog-generator (0.93); lidge-jun/cli-jaw-skills:changelog-generator (0.59); wangyiyang/dev-agent-skills:changelog-generator (0.59); majiayu000/claude-skill-registry-data:data/git-changelog (0.54); majiayu000/claude-skill-registry-data:data/repo-changelog (0.54)

### Test the companion web page in a real browser -> install

Install it: anthropics/skills:skills/webapp-testing fits 0.87 (LLM 3/3, lexical 0.63); license Apache-2.0 from skills/webapp-testing/LICENSE.txt (text match 0.95); 208,500 stars on anthropics/skills, risk medium.

Install (Puzzle never runs these; read the skill first):

```bash
/plugin marketplace add anthropics/skills
/plugin install <the plugin that contains skills/webapp-testing>  (names are in anthropics/skills/.claude-plugin/marketplace.json)
```

License: Keep the original copyright line and license text with the copied files.; Apache-2.0: carry the upstream NOTICE file if it has one; state changes.

Risks: ships 4 script(s) the agent may run (read them first)

Candidates: anthropics/skills:skills/webapp-testing (0.87); ComposioHQ/awesome-claude-skills:webapp-testing (0.85); lackeyjb/playwright-skill (0.81); testdino-hq/playwright-skill (0.78); addyosmani/agent-skills:skills/browser-testing-with-devtools (0.62)

### Expose the music graph to agents as an MCP server -> install

Install it: anthropics/skills:skills/mcp-builder fits 0.88 (LLM 3/3, lexical 0.64); license Apache-2.0 from skills/mcp-builder/LICENSE.txt (text match 0.95); 208,500 stars on anthropics/skills, risk medium.

Install (Puzzle never runs these; read the skill first):

```bash
/plugin marketplace add anthropics/skills
/plugin install <the plugin that contains skills/mcp-builder>  (names are in anthropics/skills/.claude-plugin/marketplace.json)
```

License: Keep the original copyright line and license text with the copied files.; Apache-2.0: carry the upstream NOTICE file if it has one; state changes.

Risks: installs packages; ships 2 script(s) the agent may run (read them first)

Candidates: anthropics/skills:skills/mcp-builder (0.88); ComposioHQ/awesome-claude-skills:mcp-builder (0.85); addyosmani/agent-skills:skills/browser-testing-with-devtools (0.60); CODE-SAURABH/OpenSkills:mcp-builder (0.39); JetBrains/skills:mcp-builder (0.39)

### Draft the launch post and social copy -> adapt

Install, then edit the SKILL.md for this role: sergebulaev/linkedin-skills fits 0.54 (LLM 2/3, lexical 0.31); license MIT from repo LICENSE (GitHub); 6,624 stars on sergebulaev/linkedin-skills, risk medium. It is close but not exact. The top match, Yaroslavle/seo-content-writer-claude-skill (0.59), has no license that allows reuse; this one is within 0.12.

Install (Puzzle never runs these; read the skill first):

```bash
/plugin marketplace add sergebulaev/linkedin-skills
/plugin install <the plugin that contains this skill>  (names are in sergebulaev/linkedin-skills/.claude-plugin/marketplace.json)
```

License: Keep the original copyright line and license text with the copied files.

Risks: ships 49 script(s) the agent may run (read them first)

Candidates: Yaroslavle/seo-content-writer-claude-skill (0.59); ComposioHQ/awesome-claude-skills:content-research-writer (0.55); sergebulaev/linkedin-skills (0.54); sociilabs/claude-content-writer (0.37); anthropics/skills:skills/doc-coauthoring (0.35)

### Make App Store screenshots with captions -> reference

Read it and write your own SKILL.md: adamlyttleapps/claude-skill-aso-appstore-screenshots fits 0.52 (lexical 0.52); license MIT from repo LICENSE (GitHub); 1,866 stars on adamlyttleapps/claude-skill-aso-appstore-screenshots, risk medium.  It needs an account or key (subscription), and the policy is free tools only.

License: Write our own code; do not paste or closely paraphrase the source.

Risks: installs packages; ships 3 script(s) the agent may run (read them first)

Candidates: adamlyttleapps/claude-skill-aso-appstore-screenshots (0.52); XiaoDuoYa/codex-with-chatgpt:skill (0.30); modbender/skill-library-mcp:data/app (0.30); nutllwhy/code-brand-film (0.30); op7418/guizang-social-card-skill (0.30)

## Sources

506 distinct skills indexed (list:ComposioHQ/awesome-claude-skills 161, list:travisvn/awesome-claude-skills 3, list:BehiSecc/awesome-claude-skills 255, collection:anthropics/skills 20, collection:obra/superpowers 15, collection:mattpocock/skills 39, collection:addyosmani/agent-skills 26, code-search:tdd 5, code-search:debugging 5, code-search:release-notes 5, code-search:web-testing 5, code-search:mcp-server 5, code-search:launch-post 5, code-search:app-store-screens 5); 27 list links outside GitHub were not checked.
Curated lists are used to discover skills only: a list's README license claim covers the list, not the skills it links, and none of the big lists ships a LICENSE file. Each skill's license comes from its own folder's LICENSE file first, then its repo's.
