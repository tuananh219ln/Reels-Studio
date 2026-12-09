# 2026-12-09 — "Tìm Google" của ảnh sản phẩm lọc nền trong suốt

Asked by the owner: the product's photo goes into the video's frame, so a photo with its background already removed saves the cutting
out. The "Tìm Google" button of the product's photo row (Build PC's product scene and Review đơn's product block) opens Google Ảnh
with `tbs=ic:trans,isz:l` (transparent, large) instead of only `isz:l`.

- Only the product's photo. A feature's photo (a close-up or a shot of the real thing) keeps `isz:l`: few of those are transparent.
- The suggested words are unchanged ("<model> png"); the member can still edit them, and a photo with a background can still be pasted.
- No setting: it is how the button works, for both series (`SansalePhotoRow`'s `transparent`).
