# GitHub publication research and decisions

This review uses GitHub's own documentation. It informs repository presentation and upload boundaries; it does not establish hiring outcomes or project accuracy.

| Guidance | Decision for CueRove |
|---|---|
| Explain purpose, usefulness and setup in the README | Lead with the scrubbing problem, three search paths, actual screenshots and a short local run sequence |
| Use relative links and image paths | Store real interface images under `docs/`; link longer usage and architecture details separately |
| Keep ordinary Git repositories manageable | Upload source, tests and small screenshots; exclude downloaded weights, environments and raw recordings |
| Document repository security and contribution expectations | Include a security policy, concise bug-report guidance, automated checks and transparent dependency findings |
| Licenses are an explicit choice | Retain model notices; do not claim the project is open source or assign a code license without a choice by its owner |
| Profile pins highlight selected work | After public release, pin CueRove and link the repository from the CV's project entry |

## Upload contents

Include application modules, styles, tested dependency pins, Windows setup scripts, automated tests, optional model smoke scripts, CI workflows, README, notices, architecture, usage, validation and small screenshots.

Exclude original uploads, personal/medical media, recognized transcripts, SQLite feedback, model weights, virtual environments, caches, local secrets and conversation/CV exports. A source manifest records exact packaged contents. Check the destination and existing files before adding a commit; preserve any unrelated repository content.

## Publication sequence

1. Confirm the accessible repository, existing default branch and visibility.
2. Validate the source-only package, documentation links and manifest.
3. Upload file contents and screenshots in a coherent commit; preserve existing content and reject unexpected branch changes.
4. Read files back, confirm the commit and inspect hosted checks. Report failures rather than displaying an invented passing badge.
5. Before using the link in applications, make the project publicly viewable if desired, select a code license deliberately, set its description/topics and pin it on the profile. Public-demo hosting remains separate.

The connector can write files and commits to an accessible repository but does not expose repository creation, visibility changes, profile pinning or About-field editing. Those steps may need the owner in GitHub's interface. A connected account alone does not guarantee that any repository is accessible.

## Sources

- [GitHub: repository README guidance](https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/customizing-your-repository/about-readmes)
- [GitHub: relative links and images](https://docs.github.com/en/get-started/writing-on-github/getting-started-with-writing-and-formatting-on-github/basic-writing-and-formatting-syntax)
- [GitHub: repository best practices](https://docs.github.com/en/repositories/creating-and-managing-repositories/best-practices-for-repositories)
- [GitHub: large files](https://docs.github.com/en/repositories/working-with-files/managing-large-files/about-large-files-on-github)
- [GitHub: licensing](https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/customizing-your-repository/licensing-a-repository)
- [GitHub: healthy contributions](https://docs.github.com/en/communities/setting-up-your-project-for-healthy-contributions)
- [GitHub: profile pinning](https://docs.github.com/en/account-and-profile/how-tos/profile-customization/pinning-items-to-your-profile)
