# Maintaining the Builder project catalog

The README has one project table. Its rows come from `docs/builder-projects.json`. Keep projects in the catalog when they're retired, and update their status as they change. A game can share an engine with another game and still have its own row when it's a separate project. A new version, view or deployment of the same project stays in the same row.

## Add or update a project

1. Find the project's name, purpose and evidence of its relationship to Builder. A repository's Builder brief, specification, design journal, template lineage or its creator's account can establish that relationship.
2. Check who should be credited and which links can be shared. A private project can have a public catalog entry with its creator's permission. Leave its link empty. Keep private evidence outside this repository.
3. Edit `docs/builder-projects.json` and keep the existing `id` if the project is already there. Write the description in a few plain words.
4. Run `python3 scripts/project_catalog.py`, then `python3 scripts/project_catalog.py --check`. Commit both the registry and the generated README. The catalog CI check catches an out-of-date table.

## What the labels mean

| Builder use | Meaning |
| --- | --- |
| Built with Builder | Evidence shows the project was started from Builder. |
| Adopted Builder | Evidence shows an existing project was moved into the setting. |
| Documented | Builder's documents or the project's public description identify its use, but the exact origin hasn't been classified. |
| Predecessor | The project helped establish the setting. Include it only if its relationship is worth documenting and distinguish it from projects built with Builder. |
| Reported | The maintainer or creator named the project. Its supporting details are still incomplete. |
| To confirm | A project is relevant to check, but we haven't established its Builder use. |

The status field describes the project's availability or stage. It doesn't describe its test results. A public project can be a prototype, and a private project can be finished. Use `Prototype`, `Private`, `Retired`, `In development`, `Public` or `Unconfirmed` as the clearest current description. The registry keeps the supporting links. A link in the README may point to a project directory or an example journal until a direct link is available.

## Keep it current

At project handoff, prepare a catalog entry for any new Builder project and any change to an existing one. If the project's creator allows a public entry, submit it to the central Builder repository. The project can be registered before it has a public release. A project built by somebody else follows the same process.

Periodically compare the catalog with the [games](https://sgilson7.github.io/games/), [tools](https://sgilson7.github.io/tools/) and [reference projects](house-styles.md) lists, public repositories and projects reported by their creators. Review new entries for evidence and permission before publishing them. Keep retired entries and correct links when projects move. The CI check verifies the table matches the registry. Discovering every project still depends on developers registering their work and the maintainer reviewing the catalog.
