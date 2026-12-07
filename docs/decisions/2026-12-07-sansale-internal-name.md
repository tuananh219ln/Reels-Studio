# 2026-12-07 — A Build PC episode names itself

Asked by the owner in the review of the Build PC screens: no "Bộ n"; the configuration in a few words, the episode, the part and
the short name, for example "Intel · Game · 30tr · Tập 2/8 · CPU i5 14400F".

## Decision

- **Set when an episode is made from a part** (`sansale_buildpc.internal_name`; the prefix is the platform or the name of the
  configuration, its purpose and its budget in millions), into `videos.name`.
- **It follows the episode's short name only while it is the app's own** (`sansale.auto_name`); a name a member typed is kept.
  An emptied name counts as the app's again at the next change of the episode.
- **Not done:** videos made before this keep their name; a later change of the configuration does not rename its episodes.
