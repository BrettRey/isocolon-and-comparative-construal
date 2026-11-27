# Checks after the arms were added to the module on 26 November (README, "Arms added after
# stage 2"):
#   1. stage 2 still reproduces: S1, beta = 0, draws 1-5 rerun through one_draw (glm grid on
#      all five, brms and pooled on draw 1) and compared fit by fit with the stored
#      results/stage2_draws_S1_b0.tsv (git-ignored; written by `sim_stage2.R run`);
#   2. the refit rule on the pooled model: chains far too short, refit under CF_REFIT.
# Run from the project root: Rscript analysis/fake-data-2026-11-26/check_repro.R
# Uses sim_stage2.R's setup (everything above its model warm-up), without running a mode.

src <- readLines("analysis/fake-data-2026-11-26/sim_stage2.R")
src <- src[seq_len(grep("^# warm the compiled models", src) - 1)]
src[grepl("^MODE <- ", src)] <- 'MODE <- "none"'
eval(parse(text = src))

stored <- read.delim(file.path(here, "results/stage2_draws_S1_b0.tsv"), stringsAsFactors = FALSE)
key <- function(x) paste(x$draw, x$arm, x$coder, x$model, x$left_out)
new <- rbind_fill(lapply(1:5, function(d) one_draw("S1", 0, d, bayes = d == 1)))
old <- stored[stored$draw %in% 1:5, ]
m <- merge(new, old, by = c("draw", "arm", "coder", "model", "left_out"), suffixes = c("", ".old"), all = TRUE)
both <- !is.na(m$n) & !is.na(m$n.old)
d_est <- abs(m$est - m$est.old)[both]
d_lo <- abs(m$lo - m$lo.old)[both]
cat("1. fits rerun:", sum(!is.na(m$n)), " stored:", sum(!is.na(m$n.old)), " matched:", sum(both), "\n")
cat("   by model:", paste(names(table(m$model[both])), table(m$model[both]), collapse = ", "), "\n")
cat("   max |est diff|:", max(d_est, na.rm = TRUE), " max |lo diff|:", max(d_lo, na.rm = TRUE),
    " estimates missing on one side only:", sum(xor(is.na(m$est), is.na(m$est.old))[both]), "\n")

set.seed(20261128)
sim <- simulate(SCEN$S1, 0.75)
arm <- cf_arms()[cf_arms()$id == "P_pooled_unit_composite", ]
r <- cf_with_refit(function(s) cf_fit_pooled(sim$codes, P, arm, s),
                   list(chains = 2, iter = 60, adapt_delta = 0.8, seed = 1, refit = TRUE))
first <- cf_fit_pooled(sim$codes, P, arm, list(chains = 2, iter = 60, adapt_delta = 0.8, seed = 1))
cat("2. pooled refit: first fit R-hat", round(first$rhat, 3), "divergences", first$ndiv,
    "| after the rule: refit", r$refit, "R-hat", round(r$rhat, 3), "divergences", r$ndiv, "problem", r$problem, "\n")
