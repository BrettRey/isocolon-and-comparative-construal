# Summarise sim_panel.R draws: one row per world x beta x fit.
#   Rscript analysis/fake-data-2026-11-27-panel/summarise_panel.R results/panel_draws_20.tsv [more files]
here <- "analysis/fake-data-2026-11-27-panel"
files <- commandArgs(trailingOnly = TRUE)
read1 <- function(f) read.delim(if (file.exists(f)) f else file.path(here, f), stringsAsFactors = FALSE)
ds <- lapply(files, read1)
cols <- unique(unlist(lapply(ds, names)))
d <- do.call(rbind, lapply(ds, function(x) { x[setdiff(cols, names(x))] <- NA; x[cols] }))
d <- d[!is.na(d$est), ]
TRUE_RATES <- c(sensO_A = 0.85, specO_A = 0.82, sensL_A = 0.60, specL_A = 0.98,
                sensO_B = 0.72, specO_B = 0.84, sensL_B = 0.85, specL_B = 0.88)
ORDER <- c("h2", "h3", "naive", "naiveX", "dep", "depk", "depkX")
key <- unique(d[, c("world", "beta", "fit")])
key <- key[order(key$world, key$beta, match(key$fit, ORDER)), ]
mc <- function(x) round(sd(x) / sqrt(length(x)), 2)
out <- do.call(rbind, lapply(seq_len(nrow(key)), function(k) {
  s <- d[d$world == key$world[k] & d$beta == key$beta[k] & d$fit == key$fit[k], ]
  b <- key$beta[k]
  r <- data.frame(world = key$world[k], beta = b, fit = key$fit[k], draws = nrow(s),
                  mean_est = round(mean(s$est), 2), mcse = mc(s$est),
                  post_sd = round(mean(s$sd), 2),
                  cover95 = round(mean(s$lo < b & s$hi > b), 2),
                  right = round(mean(s$lo > 0), 2), wrong = round(mean(s$hi < 0), 2),
                  flagged = round(mean(s$rhat > 1.01 | s$ndiv > 0), 2))
  for (v in names(TRUE_RATES)) r[[paste0(v, "_err")]] <- round(mean(s[[v]]) - TRUE_RATES[[v]], 2)
  r$T33 <- r$T22 <- r$kap <- r$kap_excl0 <- NA
  if ("T33" %in% names(s) && any(!is.na(s$T33))) { r$T33 <- round(mean(s$T33), 2); r$T22 <- round(mean(s$T22), 2) }
  if ("kap" %in% names(s) && any(!is.na(s$kap))) { r$kap <- round(mean(s$kap), 2); r$kap_excl0 <- round(mean(s$kap_lo > 0 | s$kap_hi < 0), 2) }
  r
}))
options(width = 250)
print(out[, c("world", "beta", "fit", "draws", "mean_est", "mcse", "post_sd", "cover95", "right", "wrong", "flagged")], row.names = FALSE)
cat("\nHuman accuracy, fitted minus true (mean over draws):\n")
print(out[, c("world", "beta", "fit", grep("_err$", names(out), value = TRUE))], row.names = FALSE)
if ("T33" %in% names(out)) {
  cat("\nShared-reading fits: P(m = 3 | s = 3), P(m = 2 | s = 2), and kap:\n")
  print(out[!is.na(out$T33), intersect(c("world", "beta", "fit", "T33", "T22", "kap", "kap_excl0"), names(out))], row.names = FALSE)
}
cat("\nModel raters, by world (share of pairs): all three classes the same; Q1 the same; a model's class right\n")
m <- unique(d[, c("world", "beta", "draw", "mod_all_same", "mod_q1_same", "mod_right")])
print(aggregate(cbind(mod_all_same, mod_q1_same, mod_right) ~ world, m, function(x) round(mean(x), 2)), row.names = FALSE)
write.table(out, file.path(here, "results", "panel_summary.tsv"), sep = "\t", row.names = FALSE, quote = FALSE)
