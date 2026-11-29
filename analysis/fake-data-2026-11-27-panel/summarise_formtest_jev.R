# Summarise sim_formtest_jev.R draws: one row per stage x world x beta x design x mode.
#   Rscript analysis/fake-data-2026-11-27-panel/summarise_formtest_jev.R results/formtest_jev_STAGE_draws.tsv [more]
# Calibration: z = (posterior mean - truth) / posterior SD;
# coverage of the central 50% and 95% intervals, with Monte Carlo SEs. Precision: mean posterior
# SD, and the mean within-draw ratio to D1 (the 200 alone) on the same simulated population,
# computed before rounding. Failed or missing fits count in `scheduled` and are reported; they
# don't enter the means. "clean" repeats bias and z for fits with R-hat <= 1.01 and no divergences.
here <- "analysis/fake-data-2026-11-27-panel"
files <- commandArgs(trailingOnly = TRUE)
stopifnot(length(files) > 0)
files <- vapply(files, function(f) if (file.exists(f)) f else file.path(here, f), "")
inputs <- lapply(files, read.delim, stringsAsFactors = FALSE)
columns <- unique(unlist(lapply(inputs, names)))
for (target in c("beta", "betaA", "betaC"))
  columns <- union(columns, paste0(target, c("_est", "_sd", "_lo50", "_hi50", "_lo95", "_hi95")))
columns <- union(columns, c("rhat", "rhat_par", "ndiv", "w4a_est", "w4c_est", "b4a_est", "sep_est", "secs", "msg"))
d <- do.call(rbind, lapply(inputs, function(x) {
  for (name in setdiff(columns, names(x))) x[[name]] <- rep(NA, nrow(x))
  x[columns]
}))
# beta_est is the mean of the two group effects. J5: groups 0.75 (antithesis) and 0 (the rest).
truth_beta <- function(world, beta) if (world == "J5") 0.375 else beta
truth_grp <- function(world, beta) if (world == "J5") c(0.75, 0) else c(beta, beta)
d$ok <- !is.na(d$beta_est)
d$clean <- d$ok & is.finite(d$rhat) & d$rhat <= 1.01 & !is.na(d$ndiv) & d$ndiv == 0
key <- unique(d[!is.na(d$design), c("stage", "world", "beta", "design", "mode")])
stopifnot(nrow(key) > 0, !anyDuplicated(d[!is.na(d$design), c(names(key), "draw")]))
key <- key[order(key$stage, key$world, key$beta, key$mode, key$design), ]
r2 <- function(v) round(v, 2)
coverage <- function(lo, hi, truth) {
  hit <- lo <= truth & hi >= truth
  c(rate = mean(hit), mcse = if (length(hit)) sqrt(mean(hit) * (1 - mean(hit)) / length(hit)) else NA)
}
out <- do.call(rbind, lapply(seq_len(nrow(key)), function(k) {
  s <- merge(d, key[k, ])
  b <- truth_beta(key$world[k], key$beta[k])
  o <- s[s$ok, ]
  n <- nrow(o)
  ref_mode <- sub("^(free|dep[-0-9.]+)", "eq", key$mode[k])
  ref_stage <- key$stage[k]
  if (ref_stage == "transport") ref_stage <- if (key$world[k] == "J1") "main" else "mismatch"
  pair_key <- intersect(c("draw", "seed"), names(d))
  sd_cols <- c("beta_sd", "betaA_sd", "betaC_sd")
  ref <- d[d$ok & d$stage == ref_stage & d$world == key$world[k] & d$beta == key$beta[k] &
             d$design == "D1" & d$mode == ref_mode, c(pair_key, sd_cols)]
  m <- merge(o[, c(pair_key, sd_cols)], ref, by = pair_key, suffixes = c("", "_d1"))
  sd_ratio <- function(name) if (nrow(m)) r2(mean(m[[name]] / m[[paste0(name, "_d1")]])) else NA
  row <- data.frame(key[k, ], scheduled = nrow(s), failed = sum(!s$ok), flagged = sum(!o$clean),
                    est_mean = r2(mean(o$beta_est)), post_sd = r2(mean(o$beta_sd)),
                    paired_with_d1 = nrow(m), sd_ratio_d1 = sd_ratio("beta_sd"),
                    sd_ratio_A_d1 = sd_ratio("betaA_sd"), sd_ratio_C_d1 = sd_ratio("betaC_sd"),
                    w4a = r2(mean(o$w4a_est)), w4c = r2(mean(o$w4c_est)), b4a = r2(mean(o$b4a_est)),
                    sep = r2(mean(o$sep_est)), mins = round(mean(o$secs) / 60, 1), stringsAsFactors = FALSE)
  tg <- truth_grp(key$world[k], key$beta[k])
  for (i in seq_along(tg)) {
    group <- c("A", "C")[i]
    param <- paste0("beta", group)
    row[[paste0("bias", group)]] <- r2(mean(o[[paste0(param, "_est")]]) - tg[i])
    row[[paste0("sd", group)]] <- r2(mean(o[[paste0(param, "_sd")]]))
    for (interval in c(50, 95)) {
      cov <- coverage(o[[paste0(param, "_lo", interval)]], o[[paste0(param, "_hi", interval)]], tg[i])
      row[[paste0("cover", interval, group)]] <- r2(cov[["rate"]])
      row[[paste0("cov_mcse", interval, group)]] <- r2(cov[["mcse"]])
    }
  }
  z <- (o$beta_est - b) / o$beta_sd
  c50 <- coverage(o$beta_lo50, o$beta_hi50, b)
  c95 <- coverage(o$beta_lo95, o$beta_hi95, b)
  oc <- o[o$clean, ]; zc <- (oc$beta_est - b) / oc$beta_sd
  cbind(row, bias = r2(mean(o$beta_est) - b), bias_mcse = r2(sd(o$beta_est) / sqrt(n)), z_mean = r2(mean(z)),
        z_sd = r2(sd(z)), z_mean_mcse = r2(sd(z) / sqrt(n)),
        cover50 = r2(c50[["rate"]]), cov_mcse50 = r2(c50[["mcse"]]),
        cover95 = r2(c95[["rate"]]), cov_mcse95 = r2(c95[["mcse"]]),
        excl0 = r2(mean(o$beta_lo95 > 0 | o$beta_hi95 < 0)),
        clean_bias = if (nrow(oc)) r2(mean(oc$beta_est) - b) else NA, clean_z_sd = if (nrow(oc) > 1) r2(sd(zc)) else NA)
}))
options(width = 260)
print(out, row.names = FALSE)
jf <- d[is.na(d$design) | !d$ok, intersect(c("stage", "world", "beta", "design", "mode", "draw", "msg"), names(d))]
if (nrow(jf)) { cat("\nFailed fits or jobs:\n"); print(head(jf, 20), row.names = FALSE) }
fl <- d[d$ok & !d$clean, c("stage", "world", "beta", "design", "mode", "draw", "rhat", "rhat_par", "ndiv")]
if (nrow(fl)) { cat("\nFlagged fits:\n"); print(head(fl, 30), row.names = FALSE) }
output <- if (length(files) == 1L && grepl("_draws\\.tsv$", files)) {
  sub("_draws\\.tsv$", "_summary.tsv", files)
} else {
  file.path(here, "results", sprintf("formtest_jev_%s_summary.tsv", paste(unique(d$stage), collapse = "_")))
}
write.table(out, output,
            sep = "\t", row.names = FALSE, quote = FALSE)

run_columns <- grep("^run_[bw][14]_g[12]_m[12]_est$", names(d), value = TRUE)
if (length(run_columns) && any(key$stage == "run_counts_control")) {
  source(file.path(here, "sim_formtest_run_counts.R"))
  run_cells <- key[key$stage == "run_counts_control", ]
  run_slopes <- do.call(rbind, lapply(seq_len(nrow(run_cells)), function(i) {
    s <- merge(d, run_cells[i, ])
    do.call(rbind, lapply(run_columns, function(column) {
      parts <- regmatches(column, regexec("^run_([bw])([14])_g([12])_m([12])_est$", column))[[1]]
      slope <- parts[2]
      question <- match(parts[3], c("1", "4"))
      group <- as.integer(parts[4])
      model <- as.integer(parts[5])
      truth <- RUN_CTRL[[slope]][question, group, model]
      field <- function(suffix) s[[sub("_est$", suffix, column)]]
      ok <- is.finite(field("_est"))
      z <- (field("_est")[ok] - truth) / field("_sd")[ok]
      c50 <- coverage(field("_lo50")[ok], field("_hi50")[ok], truth)
      c95 <- coverage(field("_lo95")[ok], field("_hi95")[ok], truth)
      data.frame(run_cells[i, ], slope = c(b = "between", w = "within")[[slope]],
                 question = as.integer(parts[3]), group = c("antithesis", "others")[group],
                 rater = c("Muse", "Claude")[model], truth = truth, scheduled = nrow(s), fitted = sum(ok),
                 bias = r2(mean(field("_est")[ok]) - truth), post_sd = r2(mean(field("_sd")[ok])),
                 z_mean = r2(mean(z)), z_sd = r2(sd(z)), z_mean_mcse = r2(sd(z) / sqrt(sum(ok))),
                 cover50 = r2(c50[["rate"]]), cov_mcse50 = r2(c50[["mcse"]]),
                 cover95 = r2(c95[["rate"]]), cov_mcse95 = r2(c95[["mcse"]]))
    }))
  }))
  if (nrow(run_slopes))
    write.table(run_slopes, sub("_summary\\.tsv$", "_run_slopes.tsv", output),
                sep = "\t", row.names = FALSE, quote = FALSE)
}
