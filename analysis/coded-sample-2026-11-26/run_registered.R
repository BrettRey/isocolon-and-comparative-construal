# The registered coded-sample analysis on the real round-2 codes (coders CT and RL).
# Written 2026-11-28, after JOIN_ALLOWED and before any fit on real codes; it only calls the
# module's registered functions (coded_fit.R) with the registered settings.
#
# Run from the project root:
#   Rscript analysis/coded-sample-2026-11-26/run_registered.R OUTDIR
# OUTDIR holds codes.tsv (both coders' clean files, comment rows dropped) and score_terms.py's
# pairs.tsv and spans.tsv. Arms run in status order (primary, sensitivity, exploratory) under
# CF_SETTINGS (brms, 4 chains x 2,000, adapt_delta 0.95, refit rule on); each group's rows are
# written as soon as it finishes. Files are read the way the fake-data run read them
# (sim_stage2.R): pairs with defaults, spans with blanks as NA, codes with blanks kept as "".
args <- commandArgs(trailingOnly = TRUE)
stopifnot(length(args) == 1)
out <- args[1]
stopifnot(file.exists("analysis/coded-sample-2026-11-26/JOIN_ALLOWED"))
source("analysis/coded-sample-2026-11-26/coded_fit.R")

codes <- read.delim(file.path(out, "codes.tsv"), stringsAsFactors = FALSE, colClasses = "character",
                    na.strings = character(0))
codes$batch <- as.integer(codes$batch)
pairs <- read.delim(file.path(out, "pairs.tsv"), stringsAsFactors = FALSE)
spans <- read.delim(file.path(out, "spans.tsv"), stringsAsFactors = FALSE, na.strings = "")

stopifnot(identical(sort(unique(codes$coder)), c("CT", "RL")),
          all(table(codes$coder) == 200),
          !anyDuplicated(codes[, c("coder", "item_id")]),
          all(codes$item_id %in% pairs$item_id),
          nrow(pairs) == 200,
          !anyNA(cf_q4(codes)))

arms <- cf_arms()
write.table(arms, file.path(out, "arms.tsv"), sep = "\t", row.names = FALSE, quote = FALSE)
desc <- cf_descriptives(codes, pairs, spans)
saveRDS(desc, file.path(out, "descriptives.rds"))
sink(file.path(out, "descriptives.txt")); print(desc); sink()

for (s in c("primary", "sensitivity", "exploratory")) {
  t0 <- Sys.time()
  res <- cf_run(codes, pairs, spans, arms = arms[arms$status == s, ], models = "brms", settings = CF_SETTINGS)
  write.table(res, file.path(out, sprintf("fits_%s.tsv", s)), sep = "\t", row.names = FALSE, quote = FALSE)
  cat(sprintf("%s: %d rows in %.1f min\n", s, nrow(res), as.numeric(difftime(Sys.time(), t0, units = "mins"))))
}
sink(file.path(out, "sessionInfo.txt")); print(sessionInfo()); sink()
cat("done\n")
