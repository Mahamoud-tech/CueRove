# Troubleshooting CueRove

| Symptom | Check |
|---|---|
| Video needs preparation | Choose Prepare videos. It builds searchable data; the status alone does not mean the file is invalid. |
| Speech has no transcript | Use Prepare & find speech or Prepare speech, check language and let initial setup finish. |
| Setup was interrupted | Reopen CueRove setup and resume. Completed model downloads are checked and reused. |
| Runtime cannot be found | Run setup first. Source checkouts need Python 3.13; the installer includes Python. |
| Search is slow | CPU inference can take minutes. Check progress before launching duplicate work. GPU support requires a compatible installation. |
| Referenced video is missing | Restore its original path or import its new location. Folder imports do not copy originals. |
| Result is wrong or missing | Review other candidates, try equivalent wording and report mode/query plus known interval. Retrieval is imperfect. |
| Export downloaded JSON | JSON is metadata. Use Download video clip for an MP4. |
| Faces repeat | Lighting and angle can split groups. Use correction controls; duplicates remain a known limitation. |
| Windows warns about setup | The preview is unsigned. Verify the download source and integrity information; do not disable Windows protections. |

Keep the app on localhost. Reports should remove tokens, private media/transcripts and full personal paths. Include expected/actual behavior and reproducible steps. Security details need a private reporting channel; see [SECURITY.md](../SECURITY.md).
