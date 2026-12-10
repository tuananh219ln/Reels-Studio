# A review's feature clip can come from a TikTok link

Date: 2026-12-10. Extends [feature clips](2026-12-09-feature-clips.md), which took a file from the computer only.

**Decision.** On a review's feature scene, a TikTok video's link pasted with "Dán", Ctrl+V or dropped is not a picture but a clip to cut:
`POST /api/sansale/<id>/clip-link` fetches it (`remote_media.download`, the same downloader as the other pasted links: public
internet only, yt-dlp for TikTok, at most 50 MB) and sends the file back; the page opens the same cutter (2-4 s) and "Cắt và dùng" keeps
the cut through `POST /api/sansale/<id>/clips`. Nothing is stored by the link call and the video row is not locked while it downloads.

**Why.** Members cut clips of a product from TikTok videos and had to download them by hand first.

**Limits.** Only review feature scenes (a Build PC feature and the product scene take pictures only); only tiktok.com links take
this path, any other pasted link is still a picture. The download runs inside the request, as the other pasted links do (up to a minute).
