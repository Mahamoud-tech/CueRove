# Security

CueRove is a local prototype, not a public multi-user service. Only the current development version is reviewed. Known dependency findings are recorded in [the dependency audit](docs/testing.md#dependency-advisories); this policy is not a claim of comprehensive security.

Do not attach credentials, personal recordings, transcripts or exploit details to public issues. Use GitHub's private vulnerability reporting option if the repository owner has enabled it. If it is unavailable, ask the maintainer through a non-sensitive issue to enable a private reporting channel; do not include the vulnerability details in that request.

Keep the app bound to localhost and use trusted media. Do not add arbitrary model/checkpoint loading or expose the app to the internet without a deployment review. Third-party model downloads remain outside this repository.
