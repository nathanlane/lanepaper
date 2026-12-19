# Migrating from lanepaper v3 to v4

V4 removes 18 public exports that duplicated standard LaTeX operations or
exposed numeric constants the package did not use. The package entry point
and its two options remain the same. Existing typography defaults and all
six paragraph profiles are retained.

Apply the replacements below to documents using the removed names before
upgrading. Older papers using v2 should first consult the frozen
[v2-to-v3 migration guide](MIGRATION.md). The current retained package API is
listed in [API_REFERENCE.md](API_REFERENCE.md).

## Paragraph shortcuts

| V3 command | Standard LaTeX replacement |
|---|---|
| `\noindentpar` | `\noindent\ignorespaces` |
| `\forceindent` | `\hspace{\parindent}\ignorespaces` |
| `\centeredpar{text}` | `{\centering\noindent text\par}` |
| `\dialogue{text}` | `\par\indent text\par` |
| `\compactpar` | `\vspace{-3.3pt}` |
| `\loosepars` | `\vspace{3.3pt}` |

The two explicit vertical spaces reproduce the previous default adjustments.
For document-specific spacing, choose the dimensions directly in the
document.
When replacing a no-argument command with a braced expression in running text,
use `\ignorespaces` if needed to preserve the original treatment of the source
space that followed the command.

`\tightpar`, `\loosepar`, `\riverlesspar`, `\balancedpar`, `\nohyphpar` and
`\techpar` retain their existing local line-breaking and spacing settings.

## Page styles, numbering and footer helpers

| V3 export | Standard LaTeX replacement |
|---|---|
| `firstpage` page style | Use `empty` with `\pagestyle` or `\thispagestyle`. |
| `\frontmatterpages` | `\pagenumbering{roman}\pagestyle{plain}` |
| `\mainmatterpages` | `\pagenumbering{arabic}\pagestyle{plain}` |
| `\unnumberedpage` | `\thispagestyle{empty}` |
| `\protectfooter` | `\vspace{13.2pt}` |
| `\fixfooter` | `\vfill` |

The retained `plain` style supplies Lanepaper's page number, and `empty`
suppresses it. The default footer and document-selected page styles continue
to behave as documented in the API reference.

## Numeric constants

The following macros were informational values in v3. None controlled the
package's typography. Replace each use with its value, or define a local
constant in the document if that name is useful to your own calculations.

| V3 macro | Value |
|---|---|
| `\goldenratio` | `1.618` |
| `\goldenratioMinor` | `0.618` |
| `\modularscale` | `1.333` |
| `\modularscaleMinor` | `0.75` |
| `\monospacescale` | `0.96` |
| `\mathscale` | `1.0` |

The monospace font is still loaded at scale `0.96`; the package's font
configuration is independent of these constants.
