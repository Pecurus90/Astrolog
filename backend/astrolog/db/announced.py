"""The SQL that ties a frame the N.I.N.A. plugin announced to the archive's (notte-col-plugin.md
par. 2), for who asks what it said of it."""

# Same shot: start to the millisecond, size and exposure, as `pipeline/fingerprint.py`; a header
# without fractions of a second is told by the file's name. The plugin sends no camera name.
SAME_SHOT = """
FROM announced_frames a JOIN frames f
  ON f.date_obs IN (substr(a.start_utc, 1, 23), substr(a.start_utc, 1, 19) || '.000')
 AND f.exposure_s BETWEEN a.exposure_s - 0.0005 AND a.exposure_s + 0.0005
 AND (a.width_px IS NULL OR f.naxis1 = a.width_px)
 AND (a.height_px IS NULL OR f.naxis2 = a.height_px)
 AND (f.date_obs = substr(a.start_utc, 1, 23) OR EXISTS (
      SELECT 1 FROM pipeline_files pf WHERE pf.frame_id = f.id AND a.file_name <> ''
         AND substr('/' || pf.rel_path, -length(a.file_name) - 1) = '/' || a.file_name))
"""
_DEFOCUSED = f"SELECT f.id {SAME_SHOT} WHERE a.defocused = 1"  # Those out of focus on purpose.
# SQL: frame `f` says how sharp its setup is: it was not put out of focus for a bright star.
FOCUSED = f"f.id NOT IN ({_DEFOCUSED})"
