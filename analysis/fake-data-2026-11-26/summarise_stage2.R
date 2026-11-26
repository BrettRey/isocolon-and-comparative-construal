# Summaries of the stage 2 draws (results/stage2_draws_*.tsv, written by sim_stage2.R).
# Writes results/stage2_summary.tsv (per scenario x beta x coder x model x arm),
# results/stage2_multiverse_null.tsv (the null distribution of the multiverse table) and
# results/stage2_exercised.tsv (whether the fake data separates each arm from its reference).
# Run from the project root: Rscript analysis/fake-data-2026-11-26/summarise_stage2.R

here <- "analysis/fake-data-2026-11-26"
files <- Sys.glob(file.path(here, "results/stage2_draws_*.tsv"))
d <- do.call(rbind, lapply(files, read.delim, stringsAsFactors = FALSE))
d <- d[!is.na(d$arm), ]
d$arm_id <- ifelse(is.na(d$left_out), d$arm, paste0(d$arm, "[-", d$left_out, "]"))
d$ok <- !is.na(d$est)
d$det <- d$ok & d$lo > 0
d$wrong <- d$ok & d$hi < 0
d$cover <- d$ok & d$lo <= d$beta & d$hi >= d$beta
d$problem <- d$model != "glm" & d$ok & ((!is.na(d$rhat) & d$rhat > 1.01) | (!is.na(d$ndiv) & d$ndiv > 0))

mcse <- function(p, n) sqrt(p * (1 - p) / n)
summ <- do.call(rbind, lapply(split(d, list(d$scenario, d$beta, d$coder, d$model, d$arm_id), drop = TRUE), function(x) {
  n <- sum(x$ok); b <- x$beta[1]
  det <- mean(x$det[x$ok]); wr <- mean(x$wrong[x$ok]); cv <- mean(x$cover[x$ok])
  ed <- x$est[x$det]
  data.frame(scenario = x$scenario[1], beta = b, coder = x$coder[1], model = x$model[1], arm = x$arm_id[1],
             status = x$status[1], draws = nrow(x), fits = n, failed = nrow(x) - n,
             mean_est = mean(x$est[x$ok]), mcse_mean = sd(x$est[x$ok]) / sqrt(n), sd_est = sd(x$est[x$ok]),
             detect = det, mcse_detect = mcse(det, n), wrong_dir = wr, mcse_wrong = mcse(wr, n),
             cover_beta = cv, mcse_cover = mcse(cv, n),
             type_m = if (b > 0 && length(ed) > 1) mean(ed) / b else NA,
             mcse_type_m = if (b > 0 && length(ed) > 1) sd(ed) / sqrt(length(ed)) / b else NA,
             n_conv = mean(x$n_conv, na.rm = TRUE), n_true = mean(x$n_true, na.rm = TRUE),
             problem_fits = if (x$model[1] == "glm") NA else mean(x$problem[x$ok]))
}))
summ <- summ[order(summ$scenario, summ$beta, summ$model, summ$coder, summ$arm), ]
write.table(summ, file.path(here, "results/stage2_summary.tsv"), sep = "\t", row.names = FALSE, quote = FALSE)

# Exercised: does the fake data ever separate an arm from its reference arm?
g <- d[d$model == "glm" & is.na(d$left_out) & d$ok, ]
ref_of <- function(a) {
  if (grepl("^S_(clause|phrase)_.*_(B|C|E|Awide|Ewide)$", a)) return(sub("_(B|C|E|Awide|Ewide)$", "_A", a))
  if (grepl("^S_clause_.*_spansize$", a)) return(sub("_spansize$", "_A", a))
  if (grepl("^S_unit_", a)) return(sub("^S_unit_(composite|lensyn)_.*$", "P_unit_\\1", a))
  NA
}
ex <- do.call(rbind, lapply(unique(g$arm), function(a) {
  r <- ref_of(a)
  if (is.na(r)) return(NULL)
  x <- g[g$arm == a, ]
  joint <- x$coder[1] %in% c("both", "either")
  y <- g[g$arm == r & (if (joint) g$coder == "A" else TRUE), ]
  m <- if (joint) match(paste(x$scenario, x$beta, x$draw), paste(y$scenario, y$beta, y$draw))
       else match(paste(x$scenario, x$beta, x$draw, x$coder), paste(y$scenario, y$beta, y$draw, y$coder))
  diff <- abs(x$est - y$est[m]) > 1e-6
  data.frame(arm = a, reference = r, compared = sum(!is.na(diff)), share_differs = mean(diff, na.rm = TRUE),
             exercised = ifelse(mean(diff, na.rm = TRUE) > 0, "yes", "not exercised by the fake data"))
}))
ex <- rbind(ex, data.frame(arm = c("S_unit_composite_prior2.5", "S_unit_lensyn_prior2.5", "S_pooled_unit_composite_prior2.5",
                                   "S_pooled_unit_lensyn_prior2.5"),
                           reference = c("P_unit_composite", "P_unit_lensyn", "P_pooled_unit_composite", "P_pooled_unit_lensyn"),
                           compared = 0, share_differs = NA,
                           exercised = "not exercised by the fake data (glm has no prior; not in the Bayesian subset)"))
write.table(ex, file.path(here, "results/stage2_exercised.tsv"), sep = "\t", row.names = FALSE, quote = FALSE)

# Null distribution of the multiverse table, per coder: glm per-coder arms, full-data fits.
mv <- g[g$beta == 0 & g$coder %in% c("A", "B"), ]
mvs <- do.call(rbind, lapply(split(mv, list(mv$scenario, mv$coder), drop = TRUE), function(x) {
  cnt <- tapply(x$det | x$wrong, x$draw, sum)
  pos <- tapply(x$det, x$draw, sum)
  w <- reshape(x[, c("draw", "arm", "est")], idvar = "draw", timevar = "arm", direction = "wide")
  cm <- suppressWarnings(cor(w[, -1], use = "pairwise.complete.obs"))
  data.frame(scenario = x$scenario[1], coder = x$coder[1], arms = length(unique(x$arm)), draws = length(cnt),
             mean_excluding_zero = mean(cnt), q95_excluding_zero = unname(quantile(cnt, 0.95)),
             p_any_excluding_zero = mean(cnt >= 1), mcse_p_any = mcse(mean(cnt >= 1), length(cnt)),
             p_any_positive = mean(pos >= 1),
             mean_arm_correlation = mean(cm[upper.tri(cm)], na.rm = TRUE))
}))
write.table(mvs, file.path(here, "results/stage2_multiverse_null.tsv"), sep = "\t", row.names = FALSE, quote = FALSE)
cat(nrow(d), "fit rows from", length(files), "files\n")
print(mvs, row.names = FALSE, digits = 3)
print(ex, row.names = FALSE)

# ---- markdown tables for the README (results/stage2_tables.md)
pct <- function(p, se) ifelse(is.na(p), "", sprintf("%.1f%% (%.1f)", 100 * p, 100 * se))
num <- function(m, se) ifelse(is.na(m), "", sprintf("%.3f (%.3f)", m, se))
md <- function(df) c(paste("|", paste(names(df), collapse = " | "), "|"),
                     paste("|", paste(rep("---", ncol(df)), collapse = " | "), "|"),
                     apply(df, 1, function(r) paste("|", paste(r, collapse = " | "), "|")))
core <- c("P_unit_composite", "P_unit_lensyn", "S_unit_lensyn_size", "S_clause_lensyn_A",
          "P_pooled_unit_composite", "P_pooled_unit_lensyn")
lines <- c("# Stage 2 tables", "", "Monte Carlo standard errors in brackets. Generated by summarise_stage2.R.", "")
for (b0 in c(TRUE, FALSE)) {
  x <- summ[summ$arm %in% core & summ$model != "glm" & (summ$beta == 0) == b0, ]
  x <- x[order(x$scenario, x$beta, match(x$coder, c("A", "B", "pooled")), match(x$arm, core)), ]
  if (!nrow(x)) next
  t <- data.frame(scenario = x$scenario, beta = x$beta, coder = x$coder, arm = x$arm, draws = x$fits,
                  mean_est = num(x$mean_est, x$mcse_mean))
  if (b0) { t$right_dir <- pct(x$detect, x$mcse_detect); t$wrong_dir <- pct(x$wrong_dir, x$mcse_wrong) }
  else { t$detect <- pct(x$detect, x$mcse_detect); t$type_m <- num(x$type_m, x$mcse_type_m)
         t$covers_beta <- pct(x$cover_beta, x$mcse_cover) }
  t$problem_fits <- ifelse(is.na(x$problem_fits), "", sprintf("%.0f%%", 100 * x$problem_fits))
  lines <- c(lines, if (b0) "## Bayesian subset, beta = 0" else "## Bayesian subset, planted beta", "", md(t), "")
}
for (b0 in c(TRUE, FALSE)) {
  x <- summ[summ$model == "glm" & !grepl("\\[", summ$arm) & (summ$beta == 0) == b0, ]
  x <- x[order(x$scenario, x$beta, x$coder, x$arm), ]
  t <- data.frame(scenario = x$scenario, beta = x$beta, coder = x$coder, arm = x$arm, draws = x$fits,
                  mean_est = num(x$mean_est, x$mcse_mean))
  if (b0) { t$right_dir <- pct(x$detect, x$mcse_detect); t$wrong_dir <- pct(x$wrong_dir, x$mcse_wrong) }
  else { t$detect <- pct(x$detect, x$mcse_detect); t$type_m <- num(x$type_m, x$mcse_type_m) }
  lines <- c(lines, if (b0) "## glm grid (fast stand-in for brms), beta = 0" else "## glm grid, planted beta", "", md(t), "")
}
lo <- summ[summ$model == "glm" & grepl("lobo\\[", summ$arm) & summ$scenario == "S1", ]
if (nrow(lo)) lines <- c(lines, "## Leave-one-batch-out (glm, S1)", "",
                         md(data.frame(beta = lo$beta, coder = lo$coder, arm = lo$arm, mean_est = num(lo$mean_est, lo$mcse_mean),
                                       right_dir = pct(lo$detect, lo$mcse_detect), wrong_dir = pct(lo$wrong_dir, lo$mcse_wrong))), "")
lines <- c(lines, "## Null distribution of the multiverse table (glm, per-coder arms, full data)", "",
           md(data.frame(scenario = mvs$scenario, coder = mvs$coder, arms = mvs$arms, draws = mvs$draws,
                         mean_excluding_zero = sprintf("%.2f", mvs$mean_excluding_zero),
                         q95 = sprintf("%.0f", mvs$q95_excluding_zero),
                         p_any = pct(mvs$p_any_excluding_zero, mvs$mcse_p_any),
                         mean_arm_correlation = sprintf("%.2f", mvs$mean_arm_correlation))), "")
cv <- do.call(rbind, lapply(split(d[d$model != "glm" & d$ok, ], d$model[d$model != "glm" & d$ok]), function(x)
  data.frame(model = x$model[1], fits = nrow(x), rhat_gt_1.01 = sprintf("%.1f%%", 100 * mean(x$rhat > 1.01, na.rm = TRUE)),
             rhat_gt_1.05 = sprintf("%.1f%%", 100 * mean(x$rhat > 1.05, na.rm = TRUE)),
             any_divergence = sprintf("%.1f%%", 100 * mean(x$ndiv > 0, na.rm = TRUE)),
             failed = sum(is.na(d$est[d$model == x$model[1]])))))
lines <- c(lines, "## Convergence", "", md(cv), "", "## Arms the fake data separates from their reference", "",
           md(ex[, c("arm", "reference", "share_differs", "exercised")]))
writeLines(lines, file.path(here, "results/stage2_tables.md"))
