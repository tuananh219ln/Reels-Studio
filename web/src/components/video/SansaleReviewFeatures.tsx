"use client";

import { ArrowDownOutlined, ArrowUpOutlined, DeleteOutlined, PlusOutlined } from "@ant-design/icons";
import { App, Button, Checkbox, Flex, Input, Typography } from "antd";
import { useState } from "react";
import SansalePhotoRow, { suggestedQuery } from "@/components/video/SansalePhotoRow";
import SansalePoint from "@/components/video/SansalePoint";
import { footageFor } from "@/lib/footageChecklist";
import {
  errorMessage,
  postForm,
  upload,
  type SansaleEpisode,
  type SansaleFeature,
  type SansalePhoto,
  type VideoDetail,
} from "@/lib/api";

const MAX_FEATURES = 5;
const TOUCH = { minHeight: 44 } as const;
const newFeatureId = () => `f_${Math.random().toString(36).slice(2, 8).padEnd(6, "0")}`;

/**
 * The "Tính năng" scenes of a Review đơn (docs/decisions/2026-12-07-review-features.md): up to three, after the price
 * scene. Each has big words, a sub line, a caption and its own picture; one without a picture is a words-only scene.
 */
export default function SansaleReviewFeatures({
  video,
  episode,
  edit,
  flush,
}: {
  video: VideoDetail;
  episode: SansaleEpisode;
  edit: (patch: Partial<SansaleEpisode>) => void;
  /** Sends what was typed in the last moments and waits for it. */
  flush: () => Promise<void>;
}) {
  const { message } = App.useApp();
  const [busy, setBusy] = useState<string | null>(null);
  const [added, setAdded] = useState<Record<string, SansalePhoto>>({});
  const features = episode.features ?? [];
  const footage = footageFor(`${episode.brand} ${episode.shortName}`);
  const photos = { ...(video.sansale?.photos ?? {}), ...added };
  const photoOf = (media?: number | null) => (media ? photos[String(media)] : undefined);

  function editFeature(index: number, patch: Partial<SansaleFeature>) {
    edit({ features: features.map((item, at) => (at === index ? { ...item, ...patch } : item)) });
  }
  function move(index: number, other: number) {
    const next = [...features];
    [next[index], next[other]] = [next[other], next[index]];
    edit({ features: next });
  }
  async function putClip(index: number, file: File, start: number, seconds: number) {
    setBusy(features[index].id ?? String(index));
    try {
      await flush();
      const photo = await upload<SansalePhoto>(`/sansale/${video.id}/clips`, file, {
        start: String(start),
        seconds: String(seconds),
      });
      setAdded((current) => ({ ...current, [String(photo.media_id)]: photo }));
      edit({
        feature_mode: "own_photo",
        features: features.map((item, at) =>
          at === index ? { ...item, photo_media: photo.media_id, point: null } : item,
        ),
      });
    } catch (err) {
      message.error(errorMessage(err));
    } finally {
      setBusy(null);
    }
  }
  async function putPicture(index: number, source: File | string) {
    setBusy(features[index].id ?? String(index));
    try {
      await flush();
      const path = `/sansale/${video.id}/photos`;
      const photo =
        typeof source === "string"
          ? await postForm<SansalePhoto>(path, { url: source })
          : await upload<SansalePhoto>(path, source);
      setAdded((current) => ({ ...current, [String(photo.media_id)]: photo }));
      edit({
        feature_mode: "own_photo",
        features: features.map((item, at) =>
          at === index ? { ...item, photo_media: photo.media_id, point: null } : item,
        ),
      });
    } catch (err) {
      message.error(errorMessage(err));
    } finally {
      setBusy(null);
    }
  }

  return (
    <Flex
      vertical
      gap={12}
      className="panel-card"
      data-testid="sansale-review-features"
      id="sansale-features"
      tabIndex={-1}
    >
      <Flex align="center" gap={8} wrap>
        <Typography.Text strong>Tính năng</Typography.Text>
        <Typography.Text type="secondary" style={{ fontSize: 12 }}>
          tối đa {MAX_FEATURES}, mỗi tính năng một cảnh sau cảnh Giá; không có ảnh thì cảnh chỉ có chữ
        </Typography.Text>
      </Flex>
      {footage && (
        <Typography.Text type="secondary" style={{ fontSize: 12 }} data-testid="sansale-footage-hint">
          Nên quay cho {footage.name}: {footage.items.join(" · ")}.
        </Typography.Text>
      )}
      {features.map((feature, index) => (
        <Flex
          key={feature.id ?? index}
          vertical
          gap={8}
          style={{ borderTop: index ? "1px solid #f0f0f0" : undefined, paddingTop: index ? 12 : 0 }}
          data-testid={`sansale-review-feature-${index + 1}`}
        >
          <Flex align="center" gap={8} wrap>
            <Typography.Text strong style={{ fontSize: 13 }}>
              Tính năng {index + 1}
            </Typography.Text>
            <Button
              size="small"
              icon={<ArrowUpOutlined />}
              aria-label={`Đưa tính năng ${index + 1} lên`}
              disabled={index === 0}
              onClick={() => move(index, index - 1)}
            />
            <Button
              size="small"
              icon={<ArrowDownOutlined />}
              aria-label={`Đưa tính năng ${index + 1} xuống`}
              disabled={index === features.length - 1}
              onClick={() => move(index, index + 1)}
            />
            <Button
              size="small"
              danger
              icon={<DeleteOutlined />}
              aria-label={`Xoá tính năng ${index + 1}`}
              onClick={() => edit({ features: features.filter((_, at) => at !== index) })}
            />
          </Flex>
          <Flex wrap gap={8}>
            <Flex vertical gap={4} style={{ flex: "1 1 220px", minWidth: 0 }}>
              <label htmlFor={`sansale-feature-${index + 1}-label`}>Chữ lớn (tối đa 16 ký tự)</label>
              <Input
                id={`sansale-feature-${index + 1}-label`}
                value={feature.label}
                maxLength={16}
                onChange={(event) => editFeature(index, { label: event.target.value })}
                style={TOUCH}
              />
            </Flex>
            <Flex vertical gap={4} style={{ flex: "1 1 220px", minWidth: 0 }}>
              <label htmlFor={`sansale-feature-${index + 1}-sub`}>Dòng phụ (tối đa 4 từ)</label>
              <Input
                id={`sansale-feature-${index + 1}-sub`}
                value={feature.sub}
                onChange={(event) => editFeature(index, { sub: event.target.value })}
                style={TOUCH}
              />
            </Flex>
          </Flex>
          <Flex vertical gap={4}>
            <label htmlFor={`sansale-feature-${index + 1}-caption`}>
              Phụ đề (tối đa 20 từ; cũng là lời đọc nếu bạn không viết lời đọc riêng)
            </label>
            <Input.TextArea
              id={`sansale-feature-${index + 1}-caption`}
              value={feature.caption}
              autoSize={{ minRows: 1 }}
              onPressEnter={(event) => event.preventDefault()}
              onChange={(event) => editFeature(index, { caption: event.target.value })}
              style={{ minHeight: 44 }}
            />
          </Flex>
          <SansalePhotoRow
            photo={photoOf(feature.photo_media)}
            empty="Chưa có ảnh hoặc clip: cảnh chỉ chữ."
            query={feature.photo_query}
            suggestion={suggestedQuery(episode.brand || episode.shortName || "", feature.label)}
            busy={busy === (feature.id ?? String(index))}
            onPicture={(source) => void putPicture(index, source)}
            onClip={(file, start, seconds) => void putClip(index, file, start, seconds)}
            onRemove={() => editFeature(index, { photo_media: null, point: null })}
            onQuery={(photo_query) => editFeature(index, { photo_query })}
          />
          <Flex wrap gap={8} align="center">
            <Flex vertical gap={4} style={{ flex: "1 1 220px", minWidth: 0 }}>
              <label htmlFor={`sansale-feature-${index + 1}-source`}>Nguồn ảnh (tự chụp, shop, hãng)</label>
              <Input
                id={`sansale-feature-${index + 1}-source`}
                value={feature.source ?? ""}
                maxLength={60}
                onChange={(event) => editFeature(index, { source: event.target.value })}
                style={TOUCH}
              />
            </Flex>
            <Checkbox
              checked={!!feature.star}
              disabled={!feature.star && features.filter((item) => item.star).length >= 2}
              onChange={(event) => editFeature(index, { star: event.target.checked })}
            >
              Tính năng ăn tiền (tối đa 2): cảnh dài hơn, chữ lớn hơn
            </Checkbox>
          </Flex>
          {photoOf(feature.photo_media) && (
            <SansalePoint
              url={photoOf(feature.photo_media)!.url}
              point={feature.point}
              onChange={(point) => editFeature(index, { point })}
            />
          )}
        </Flex>
      ))}
      {features.length < MAX_FEATURES && (
        <div>
          <Button
            type="link"
            icon={<PlusOutlined />}
            data-testid="sansale-add-review-feature"
            onClick={() =>
              edit({
                feature_mode: "own_photo",
                features: [
                  ...features,
                  { id: newFeatureId(), label: "", sub: "", caption: "", focus: null, icon: "none" },
                ],
              })
            }
          >
            Thêm tính năng
          </Button>
        </div>
      )}
    </Flex>
  );
}

/**
 * "Ảnh: [Dán] [Tìm Google] [Chọn từ máy]" of a Review's product scene: the member's own picture, which comes before the
 * product's stored one (the stock picture shows until there is one).
 */
export function SansaleReviewProductPhoto({
  video,
  episode,
  edit,
  flush,
}: {
  video: VideoDetail;
  episode: SansaleEpisode;
  edit: (patch: Partial<SansaleEpisode>) => void;
  flush: () => Promise<void>;
}) {
  const { message } = App.useApp();
  const [busy, setBusy] = useState(false);
  const [added, setAdded] = useState<Record<string, SansalePhoto>>({});
  const photos = { ...(video.sansale?.photos ?? {}), ...added };
  const photo = episode.photo_media ? photos[String(episode.photo_media)] : undefined;

  async function putPicture(source: File | string) {
    setBusy(true);
    try {
      await flush();
      const path = `/sansale/${video.id}/photos`;
      const made =
        typeof source === "string"
          ? await postForm<SansalePhoto>(path, { url: source })
          : await upload<SansalePhoto>(path, source);
      setAdded((current) => ({ ...current, [String(made.media_id)]: made }));
      edit({ photo_media: made.media_id });
    } catch (err) {
      message.error(errorMessage(err));
    } finally {
      setBusy(false);
    }
  }

  return (
    <SansalePhotoRow
      photo={photo}
      empty={
        episode.photo
          ? "Đang dùng ảnh của sản phẩm trong kho; dán ảnh khác để thay."
          : "Chưa có ảnh: khung sản phẩm sẽ trống."
      }
      query={undefined}
      suggestion={suggestedQuery(episode.brand || episode.shortName || "")}
      transparent
      busy={busy}
      onPicture={(source) => void putPicture(source)}
      onRemove={() => edit({ photo_media: null })}
      onQuery={() => {}}
    />
  );
}
