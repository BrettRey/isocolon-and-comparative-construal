# Summaries of the pooled-prior checks added after stage 2 (README, "Arms added after stage 2").
# Inputs: results/newarms_acc2_draws.tsv and results/newarms_oracle_draws.tsv (tracked), and for
# the SD 1, registered-centre side the stage 2 draws results/stage2_draws_S1_b0.tsv,
# stage2_draws_S1_b1.5.tsv and stage2_draws_S3_b1.5.tsv (git-ignored; `sim_stage2.R run`).
# Outputs: results/newarms_acc2_summary.tsv and results/newarms_oracle_summary.tsv.
# Run from the project root: Rscript analysis/fake-data-2026-11-26/summarise_newarms.R

h <- "analysis/fake-data-2026-11-26/results"
stage2 <- function(f) { x <- read.delim(file.path(h, paste0("stage2_draws_", f, ".tsv"))); x[x$model == "pooled" & x$draw <= 100, ] }
stats <- function(e, lo, hi, rh, nd, beta) c(mean = mean(e), mcse = sd(e) / sqrt(length(e)), detect = mean(lo > 0),
                                             wrong = mean(hi < 0), cover = mean(lo < beta & hi > beta),
                                             width = mean(hi - lo), problem = mean(rh > 1.01 | nd > 0))
acc <- c("sensO_A", "specO_A", "sensL_A", "specL_A", "sensO_B", "specO_B", "sensL_B", "specL_B")

# SD 2 against SD 1, draw for draw
a <- read.delim(file.path(h, "newarms_acc2_draws.tsv"))
b <- do.call(rbind, lapply(c("S1_b0", "S1_b1.5", "S3_b1.5"), stage2))
b$arm <- paste0(sub("^P_pooled", "S_pooled", b$arm), "_acc2")
m <- merge(a, b, by = c("scenario", "beta", "draw", "arm"), suffixes = c("", ".sd1"))
stopifnot(nrow(m) == nrow(a), all(m$n_true == m$n_true.sd1))
one <- function(x, sfx, label) data.frame(scenario = x$scenario[1], beta = x$beta[1],
  measure = sub("S_pooled_unit_|_acc2", "", x$arm[1]), prior_sd = label,
  t(stats(x[[paste0("est", sfx)]], x[[paste0("lo", sfx)]], x[[paste0("hi", sfx)]], x[[paste0("rhat", sfx)]],
          x[[paste0("ndiv", sfx)]], x$beta[1])), t(setNames(colMeans(x[paste0(acc, sfx)]), acc)))
out <- do.call(rbind, lapply(split(m, list(m$scenario, m$beta, m$arm), drop = TRUE),
                             function(x) rbind(one(x, ".sd1", "1"), one(x, "", "2"))))
write.table(out, file.path(h, "newarms_acc2_summary.tsv"), sep = "\t", row.names = FALSE, quote = FALSE)
print(out[, 1:11], digits = 3, row.names = FALSE)

# S3 with the accuracy priors centred on the true rates, against the registered centres
o <- read.delim(file.path(h, "newarms_oracle_draws.tsv"))
s <- stage2("S3_b1.5")
m <- merge(o, s, by = c("draw", "arm"), suffixes = c("", ".s2"))
stopifnot(all(m$n_true == m$n_true.s2))
r <- m[m$centres == "registered", ]
cat("registered-centre refits against stage 2:", nrow(r), "fits, max |est diff|", max(abs(r$est - r$est.s2)), "\n")
t <- m[m$centres == "true S3 rates", ]
one <- function(x, sfx, label) data.frame(measure = sub("P_pooled_unit_", "", x$arm[1]), centres = label,
  t(stats(x[[paste0("est", sfx)]], x[[paste0("lo", sfx)]], x[[paste0("hi", sfx)]], x[[paste0("rhat", sfx)]],
          x[[paste0("ndiv", sfx)]], 1.5)), t(setNames(colMeans(x[paste0(acc, sfx)]), acc)))
out <- do.call(rbind, lapply(split(t, t$arm), function(x) rbind(one(x, ".s2", "registered"), one(x, "", "true S3 rates"))))
write.table(out, file.path(h, "newarms_oracle_summary.tsv"), sep = "\t", row.names = FALSE, quote = FALSE)
print(out, digits = 2, row.names = FALSE)
