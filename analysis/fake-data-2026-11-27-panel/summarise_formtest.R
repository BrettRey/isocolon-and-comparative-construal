# Summarise sim_formtest.R draws: one row per kappa x beta x form-test pairs x extension pairs.
#   Rscript analysis/fake-data-2026-11-27-panel/summarise_formtest.R results/formtest_draws_N.tsv [more]
here <- "analysis/fake-data-2026-11-27-panel"
files <- commandArgs(trailingOnly = TRUE)
ds <- lapply(files, function(f) read.delim(if (file.exists(f)) f else file.path(here, f), stringsAsFactors = FALSE))
d <- do.call(rbind, ds)
d <- d[!is.na(d$est), ]
key <- unique(d[, c("kappa", "beta", "ft", "ext")])
key <- key[order(key$kappa, key$beta, key$ext, key$ft), ]
out <- do.call(rbind, lapply(seq_len(nrow(key)), function(k) {
  s <- merge(d, key[k, ])
  b <- key$beta[k]
  data.frame(key[k, ], draws = nrow(s), bias = round(mean(s$est) - b, 2), post_sd = round(mean(s$sd), 2),
             cover95 = round(mean(s$lo < b & s$hi > b), 2), right = round(mean(s$lo > 0), 2),
             wrong = round(mean(s$hi < 0), 2), kap = round(mean(s$kap), 2), kap_sd = round(mean(s$kap_sd), 2),
             kap_excl0 = round(mean(s$kap_lo > 0 | s$kap_hi < 0), 2),
             flagged = round(mean(s$rhat > 1.01 | s$ndiv > 0), 2), mins = round(mean(s$secs) / 60, 1))
}))
options(width = 200)
print(out, row.names = FALSE)
write.table(out, file.path(here, "results", "formtest_summary.tsv"), sep = "\t", row.names = FALSE, quote = FALSE)
