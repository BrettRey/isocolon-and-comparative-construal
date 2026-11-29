# Summarise sim_formtest2.R draws: one row per world x beta x rewrites x extension x flags.
# Calibration: z = (estimate - truth) / posterior SD, whose mean and SD should be near 0 and 1;
# coverage of the 95% interval and of the central 50% (|z| < 0.674, a normal approximation),
# each with its Monte Carlo SE. Precision: mean posterior SD, and its ratio to the 200 alone.
# Bias and z are also given for fits with R-hat <= 1.01 and no divergences ("clean").
#   Rscript analysis/fake-data-2026-11-27-panel/summarise_formtest2.R results/formtest2_matched_draws.tsv [more]
here <- "analysis/fake-data-2026-11-27-panel"
files <- commandArgs(trailingOnly = TRUE)
d <- do.call(rbind, lapply(files, function(f) {
  x <- read.delim(if (file.exists(f)) f else file.path(here, f), stringsAsFactors = FALSE)
  x[setdiff(c("kap_est", "kapo_est", "lor_c_est", "vc_est"), names(x))] <- NA
  x
}))
d$flags[is.na(d$flags)] <- ""
d$clean <- d$rhat <= 1.01 & d$ndiv == 0
fails <- d[is.na(d$beta_est), ]
d <- d[!is.na(d$beta_est), ]
key <- unique(d[, c("world", "beta", "ft", "ext", "flags")])
key <- key[order(key$world, key$beta, key$flags, key$ext, key$ft), ]
row <- function(s, b) {
  z <- (s$beta_est - b) / s$beta_sd
  c95 <- mean(s$beta_lo < b & s$beta_hi > b); c50 <- mean(abs(z) < 0.674)
  mcse <- function(p) round(sqrt(p * (1 - p) / nrow(s)), 2)
  data.frame(
  draws = nrow(s), bias = round(mean(s$beta_est) - b, 2), bias_mcse = round(sd(s$beta_est) / sqrt(nrow(s)), 2),
  z_mean = round(mean(z), 2), z_sd = round(sd(z), 2),
  cover50 = round(c50, 2), cover50_mcse = mcse(c50), cover95 = round(c95, 2), cover95_mcse = mcse(c95),
  post_sd = round(mean(s$beta_sd), 2), excl0_pos = round(mean(s$beta_lo > 0), 2), excl0_neg = round(mean(s$beta_hi < 0), 2),
  kap = round(mean(s$kap_est), 2), kap_sd = round(mean(s$kap_sd), 2),
  kapo = round(mean(s$kapo_est), 2), lor_c = round(mean(s$lor_c_est), 1), vc = round(mean(s$vc_est), 2))
}
out <- do.call(rbind, lapply(seq_len(nrow(key)), function(k) {
  s <- merge(d, key[k, ])
  b <- key$beta[k]
  cbind(key[k, ], row(s, b), flagged = sum(!s$clean),
        clean_bias = if (any(s$clean)) round(mean(s$beta_est[s$clean]) - b, 2) else NA,
        clean_z_sd = if (sum(s$clean) > 1) round(sd((s$beta_est[s$clean] - b) / s$beta_sd[s$clean]), 2) else NA,
        mins = round(mean(s$secs) / 60, 1))
}))
# Precision against the 200 alone (no rewrites, no extension), same world and beta.
ref <- out[out$ft == 0 & out$ext == 0 & out$flags == "", c("world", "beta", "post_sd")]
names(ref)[3] <- "sd_200"
out <- merge(out, ref, all.x = TRUE)
out$sd_ratio <- round(out$post_sd / out$sd_200, 2)
out$sd_200 <- NULL
out <- out[order(out$world, out$beta, out$flags, out$ext, out$ft), ]
options(width = 250)
print(out, row.names = FALSE)
if (nrow(fails)) cat(nrow(fails), "fits failed:", unique(fails$msg), "\n")
fl <- d[!d$clean, c("world", "beta", "ft", "ext", "draw", "rhat", "rhat_par", "ndiv")]
if (nrow(fl)) { cat("\nFlagged fits:\n"); print(fl, row.names = FALSE) }
stages <- paste(unique(d$stage), collapse = "_")
write.table(out, file.path(here, "results", sprintf("formtest2_%s_summary.tsv", stages)), sep = "\t",
            row.names = FALSE, quote = FALSE)
