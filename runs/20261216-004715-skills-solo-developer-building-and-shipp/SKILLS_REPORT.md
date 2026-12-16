# Skills kit: Solo developer building and shipping Music Mapper, a macOS app (Swift) with a Py

7 capabilities (yaml); 4 adapt, 3 reference.

| Capability | Decision | Skill | License | Risk |
|---|---|---|---|---|
| Write tests first and keep them passing | **adapt** | mattpocock/skills:skills/engineering/tdd | MIT | low |
| Find the root cause of a bug before changing code | **adapt** | addyosmani/agent-skills:skills/debugging-and-error-recovery | MIT | medium |
| Turn commits into user-facing release notes | **reference** | ComposioHQ/awesome-claude-skills:changelog-generator | none | low |
| Test the companion web page in a real browser | **adapt** | anthropics/skills:skills/webapp-testing | Apache-2.0 | medium |
| Expose the music graph to agents as an MCP server | **adapt** | anthropics/skills:skills/mcp-builder | Apache-2.0 | medium |
| Draft the launch post and social copy | **reference** | Yaroslavle/seo-content-writer-claude-skill | none | low |
| Make App Store screenshots with captions | **reference** | adamlyttleapps/claude-skill-aso-appstore-screenshots | MIT | medium |

## Per capability

### Write tests first and keep them passing -> adapt

Install, then edit the SKILL.md for this role: mattpocock/skills:skills/engineering/tdd fits 0.66 (lexical 0.66); license MIT from repo LICENSE (GitHub); 348,563 stars on mattpocock/skills, risk low. It is close but not exact.

Install (Puzzle never runs these; read the skill first):

```bash
/plugin marketplace add mattpocock/skills
/plugin install <the plugin that contains skills/engineering/tdd>  (names are in mattpocock/skills/.claude-plugin/marketplace.json)
```

License: Keep the original copyright line and license text with the copied files.

Candidates: mattpocock/skills:skills/engineering/tdd (0.66); addyosmani/agent-skills:skills/test-driven-development (0.58); obra/superpowers:skills/test-driven-development (0.58); addyosmani/agent-skills:skills/doubt-driven-development (0.42); addyosmani/agent-skills:skills/constraint-driven-development (0.39)

### Find the root cause of a bug before changing code -> adapt

Install, then edit the SKILL.md for this role: addyosmani/agent-skills:skills/debugging-and-error-recovery fits 0.60 (lexical 0.60); license MIT from repo LICENSE (GitHub); 125,087 stars on addyosmani/agent-skills, risk medium. It is close but not exact.

Install (Puzzle never runs these; read the skill first):

```bash
/plugin marketplace add addyosmani/agent-skills
/plugin install <the plugin that contains skills/debugging-and-error-recovery>  (names are in addyosmani/agent-skills/.claude-plugin/marketplace.json)
```

License: Keep the original copyright line and license text with the copied files.

Risks: installs packages

Candidates: addyosmani/agent-skills:skills/debugging-and-error-recovery (0.60); obra/superpowers:skills/systematic-debugging (0.59); obra/superpowers:skills/root-cause-tracing (0.50); addyosmani/agent-skills:skills/test-driven-development (0.32); Heldinhow/awesome-opencode-dev-skills:debugging (0.30)

### Turn commits into user-facing release notes -> reference

Read it and write your own SKILL.md: ComposioHQ/awesome-claude-skills:changelog-generator fits 0.79 (lexical 0.79); license none from no LICENSE file (README claims are not a license); 81,721 stars on ComposioHQ/awesome-claude-skills, risk low. Its license does not allow copying it into your setup.

License: No license found: all rights reserved, so read only.

Candidates: ComposioHQ/awesome-claude-skills:changelog-generator (0.79); lidge-jun/cli-jaw-skills:changelog-generator (0.46); wangyiyang/dev-agent-skills:changelog-generator (0.46); addyosmani/agent-skills:skills/frontend-ui-engineering (0.35); uxKero/anydesign (0.33)

### Test the companion web page in a real browser -> adapt

Install, then edit the SKILL.md for this role: anthropics/skills:skills/webapp-testing fits 0.63 (lexical 0.63); license Apache-2.0 from skills/webapp-testing/LICENSE.txt (text match 0.95); 208,500 stars on anthropics/skills, risk medium. It is close but not exact.

Install (Puzzle never runs these; read the skill first):

```bash
/plugin marketplace add anthropics/skills
/plugin install <the plugin that contains skills/webapp-testing>  (names are in anthropics/skills/.claude-plugin/marketplace.json)
```

License: Keep the original copyright line and license text with the copied files.; Apache-2.0: carry the upstream NOTICE file if it has one; state changes.

Risks: ships 4 script(s) the agent may run (read them first)

Candidates: anthropics/skills:skills/webapp-testing (0.63); ComposioHQ/awesome-claude-skills:webapp-testing (0.57); addyosmani/agent-skills:skills/browser-testing-with-devtools (0.53); lackeyjb/playwright-skill (0.47); IPedrax/OmniSkill:skills/webapp-testing (0.43)

### Expose the music graph to agents as an MCP server -> adapt

Install, then edit the SKILL.md for this role: anthropics/skills:skills/mcp-builder fits 0.64 (lexical 0.64); license Apache-2.0 from skills/mcp-builder/LICENSE.txt (text match 0.95); 208,500 stars on anthropics/skills, risk medium. It is close but not exact.

Install (Puzzle never runs these; read the skill first):

```bash
/plugin marketplace add anthropics/skills
/plugin install <the plugin that contains skills/mcp-builder>  (names are in anthropics/skills/.claude-plugin/marketplace.json)
```

License: Keep the original copyright line and license text with the copied files.; Apache-2.0: carry the upstream NOTICE file if it has one; state changes.

Risks: installs packages; ships 2 script(s) the agent may run (read them first)

Candidates: anthropics/skills:skills/mcp-builder (0.64); addyosmani/agent-skills:skills/browser-testing-with-devtools (0.60); ComposioHQ/awesome-claude-skills:mcp-builder (0.57); yvgude/lean-ctx (0.49); CODE-SAURABH/OpenSkills:mcp-builder (0.49)

### Draft the launch post and social copy -> reference

Read it and write your own SKILL.md: Yaroslavle/seo-content-writer-claude-skill fits 0.44 (lexical 0.44); license none from no LICENSE file (README claims are not a license); 49 stars on Yaroslavle/seo-content-writer-claude-skill, risk low. Its license does not allow copying it into your setup.

License: No license found: all rights reserved, so read only.

Candidates: Yaroslavle/seo-content-writer-claude-skill (0.44); sociilabs/claude-content-writer (0.44); TheQmaks/crowdcast (0.38); anthropics/skills:skills/doc-coauthoring (0.37); ComposioHQ/awesome-claude-skills:content-research-writer (0.34)

### Make App Store screenshots with captions -> reference

Read it and write your own SKILL.md: adamlyttleapps/claude-skill-aso-appstore-screenshots fits 0.52 (lexical 0.52); license MIT from repo LICENSE (GitHub); 1,866 stars on adamlyttleapps/claude-skill-aso-appstore-screenshots, risk medium.  It needs an account or key (subscription), and the policy is free tools only.

License: Write our own code; do not paste or closely paraphrase the source.

Risks: installs packages; ships 3 script(s) the agent may run (read them first)

Candidates: adamlyttleapps/claude-skill-aso-appstore-screenshots (0.52); XiaoDuoYa/codex-with-chatgpt:skill (0.30); modbender/skill-library-mcp:data/app (0.30); nutllwhy/code-brand-film (0.30); op7418/guizang-social-card-skill (0.30)

## Sources

506 distinct skills indexed (list:ComposioHQ/awesome-claude-skills 161, list:travisvn/awesome-claude-skills 3, list:BehiSecc/awesome-claude-skills 255, collection:anthropics/skills 20, collection:obra/superpowers 15, collection:mattpocock/skills 39, collection:addyosmani/agent-skills 26, code-search:tdd 5, code-search:debugging 5, code-search:release-notes 5, code-search:web-testing 5, code-search:mcp-server 5, code-search:launch-post 5, code-search:app-store-screens 5); 27 list links outside GitHub were not checked.
Curated lists are used to discover skills only: a list's README license claim covers the list, not the skills it links, and none of the big lists ships a LICENSE file. Each skill's license comes from its own folder's LICENSE file first, then its repo's.
