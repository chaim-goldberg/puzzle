# Skills kit: Product marketing lead at a 30-person B2B SaaS company: launches, competitive po

7 capabilities (llm:claude-cli); 4 adapt, 1 build, 1 install, 1 reference.

| Capability | Decision | Skill | License | Risk |
|---|---|---|---|---|
| Product launch plan builder | **build** | - | - | - |
| Competitive battlecard builder | **install** | About-Intelligence/awesome-marketing-skills:skills/competitive-battlecard | MIT | low |
| Positioning and messaging framework | **adapt** | asgard-ai-platform/skills:biz-stp | MIT | low |
| Weekly customer newsletter assembler | **adapt** | humbertobellor/henterprise:marketing/newsletter-writer | MIT | low |
| Sales enablement asset creator | **adapt** | Fully-Powered-AI/sales-workflow-templates:objection-answers-and-sales-one-pager | MIT | low |
| Release notes to marketing copy | **reference** | ComposioHQ/awesome-claude-skills:changelog-generator | none | low |
| Customer story and proof builder | **adapt** | vijayphd/ai-for-educators:skills/case-study-writer | CC-BY-4.0 | low |

## Per capability

### Product launch plan builder -> build

The closest skill, addyosmani/agent-skills:skills/shipping-and-launch, fits only 0.35 (< 0.35). Write a new skill: a draft is in kit/.

Candidates: addyosmani/agent-skills:skills/shipping-and-launch (0.35); deanpeters/Product-Manager-Skills (0.32); majiayu000/claude-skill-registry-data:data/prd-generator (0.32); majiayu000/claude-skill-registry-data:other/stage-launch (0.32); Digidai/product-manager-skills (0.31)

Draft: `kit/launch-plan-builder/SKILL.md`

### Competitive battlecard builder -> install

Install it: About-Intelligence/awesome-marketing-skills:skills/competitive-battlecard fits 0.78 (LLM 3/3, lexical 0.37); license MIT from repo LICENSE (GitHub); 14 stars on About-Intelligence/awesome-marketing-skills, risk low.

Install (Puzzle never runs these; read the skill first):

```bash
git clone https://github.com/About-Intelligence/awesome-marketing-skills.git /tmp/competitive-battlecard-src && git -C /tmp/competitive-battlecard-src checkout 7d7baca1e144
cp -R /tmp/competitive-battlecard-src/skills/competitive-battlecard ~/.claude/skills/competitive-battlecard   # keep its LICENSE file with it
```

License: Keep the original copyright line and license text with the copied files.

Candidates: About-Intelligence/awesome-marketing-skills:skills/competitive-battlecard (0.78); The-Utopia-Studio/skills:plugins/utopia-gtm/skills/competitive-battlecard (0.78); akillness/jeo-skills:.agent-skills/competitive-battlecard (0.78); imMamdouhaboammar/prepilot-for-marketing:skills/competitive-battlecard (0.78); varunk130/ai-gtm-skill-library:gtm-skills/competitive-battlecard (0.78)

### Positioning and messaging framework -> adapt

Install, then edit the SKILL.md for this role: asgard-ai-platform/skills:biz-stp fits 0.54 (LLM 2/3, lexical 0.30); license MIT from repo LICENSE (GitHub); 253 stars on asgard-ai-platform/skills, risk low. It is close but not exact. The top match, ajquintal/founder-os:skills/positioning (0.54), has no license that allows reuse; this one is within 0.12.

Install (Puzzle never runs these; read the skill first):

```bash
git clone https://github.com/asgard-ai-platform/skills.git /tmp/biz-stp-src && git -C /tmp/biz-stp-src checkout 4e7f4f8e3898
cp -R /tmp/biz-stp-src/biz-stp ~/.claude/skills/biz-stp   # keep its LICENSE file with it
```

License: Keep the original copyright line and license text with the copied files.

Candidates: ajquintal/founder-os:skills/positioning (0.54); asgard-ai-platform/skills:biz-stp (0.54); majiayu000/claude-skill-registry-data:data/positioning (0.54); menkesu/awesome-pm-skills:skills/position (0.54); rampstackco/claude-skills (0.32)

### Weekly customer newsletter assembler -> adapt

Install, then edit the SKILL.md for this role: humbertobellor/henterprise:marketing/newsletter-writer fits 0.54 (LLM 2/3, lexical 0.30); license MIT from repo LICENSE (GitHub); 7 stars on humbertobellor/henterprise, risk low. It is close but not exact.

Install (Puzzle never runs these; read the skill first):

```bash
git clone https://github.com/humbertobellor/henterprise.git /tmp/newsletter-writer-src && git -C /tmp/newsletter-writer-src checkout 01d625e8d9dd
cp -R /tmp/newsletter-writer-src/marketing/newsletter-writer ~/.claude/skills/newsletter-writer   # keep its LICENSE file with it
```

License: Keep the original copyright line and license text with the copied files.

Candidates: humbertobellor/henterprise:marketing/newsletter-writer (0.54); inbharatai/claude-skills:skills/newsletter-writer (0.54); lionelsimai/claude-skills-collection:skills/newsletter-writer (0.54); travsteward/openwriter:skills/newsletter-writer (0.54); walterwritesai/walter-skills:skills/newsletter-writer (0.54)

### Sales enablement asset creator -> adapt

Install, then edit the SKILL.md for this role: Fully-Powered-AI/sales-workflow-templates:objection-answers-and-sales-one-pager fits 0.55 (LLM 2/3, lexical 0.32); license MIT from objection-answers-and-sales-one-pager/LICENSE (text match 0.90); 0 stars on Fully-Powered-AI/sales-workflow-templates, risk low. It is close but not exact.

Install (Puzzle never runs these; read the skill first):

```bash
git clone https://github.com/Fully-Powered-AI/sales-workflow-templates.git /tmp/objection-answers-and-sales-one-pager-src && git -C /tmp/objection-answers-and-sales-one-pager-src checkout b83b45ec7346
cp -R /tmp/objection-answers-and-sales-one-pager-src/objection-answers-and-sales-one-pager ~/.claude/skills/objection-answers-and-sales-one-pager   # keep its LICENSE file with it
```

License: Keep the original copyright line and license text with the copied files.

Candidates: Fully-Powered-AI/sales-workflow-templates:objection-answers-and-sales-one-pager (0.55); Smokeytitan/second-brain-kit:skills/sales-one-pager (0.55); anthropics/skills:skills/pptx (0.54); Everyone-Needs-A-Copilot/claude-copilot:.claude/skills/sales/create-an-asset (0.54); SkillMedev/skills:skills/sales-enablement-kit (0.54)

### Release notes to marketing copy -> reference

Read it and write your own SKILL.md: ComposioHQ/awesome-claude-skills:changelog-generator fits 0.81 (LLM 3/3, lexical 0.47); license none from no LICENSE file (README claims are not a license); 81,721 stars on ComposioHQ/awesome-claude-skills, risk low. Its license does not allow copying it into your setup.

License: No license found: all rights reserved, so read only.

Candidates: ComposioHQ/awesome-claude-skills:changelog-generator (0.81); lidge-jun/cli-jaw-skills:changelog-generator (0.55); wangyiyang/dev-agent-skills:changelog-generator (0.55); sundial-org/awesome-openclaw-skills:skills/changelog-gen (0.54); majiayu000/claude-skill-registry-data:data/git-changelog (0.32)

### Customer story and proof builder -> adapt

Install, then edit the SKILL.md for this role: vijayphd/ai-for-educators:skills/case-study-writer fits 0.56 (LLM 2/3, lexical 0.36); license CC-BY-4.0 from repo LICENSE (GitHub); 0 stars on vijayphd/ai-for-educators, risk low. It is close but not exact.

Install (Puzzle never runs these; read the skill first):

```bash
git clone https://github.com/vijayphd/ai-for-educators.git /tmp/case-study-writer-src && git -C /tmp/case-study-writer-src checkout 47af0dcaef51
cp -R /tmp/case-study-writer-src/skills/case-study-writer ~/.claude/skills/case-study-writer   # keep its LICENSE file with it
```

License: Keep the original copyright line and license text with the copied files.

Candidates: vijayphd/ai-for-educators:skills/case-study-writer (0.56); heidimillerpresents-png/claude-skills:case-study-pipeline (0.54); ommakes/Skills:case-study (0.54); duncan-buildroom/freeskills:thread-writer (0.32); michalparkola/tapestry-skills-for-claude-code:article-extractor (0.30)

## Sources

505 distinct skills indexed (list:ComposioHQ/awesome-claude-skills 161, list:travisvn/awesome-claude-skills 3, list:BehiSecc/awesome-claude-skills 255, collection:anthropics/skills 20, collection:obra/superpowers 15, collection:mattpocock/skills 39, collection:addyosmani/agent-skills 26, code-search:launch-plan-builder 5, code-search:competitive-battlecard 5, code-search:positioning-messaging-doc 5, code-search:weekly-newsletter-draft 5, code-search:sales-enablement-kit 5, code-search:release-notes-to-copy 5, code-search:customer-proof-collector 5); 27 list links outside GitHub were not checked.
Curated lists are used to discover skills only: a list's README license claim covers the list, not the skills it links, and none of the big lists ships a LICENSE file. Each skill's license comes from its own folder's LICENSE file first, then its repo's.
