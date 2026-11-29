# Run-count observations for the synthetic Muse/Claude arm. This file does not read real replies.
# Rows of base, separation, and SD are Q1 and Q4. Columns are Muse and Claude.
# Base and total SD match the first two binomial-mixture moments within each
# model (Q4 among three decisive yes runs). The Q1 share matches 1,573/1,800
# cross-model agreements. The Q4 share matches 84/990 joint conventional
# reports among pairs with three decisive answers from both raters. Both
# moment matches are conditional on the generator's assumed separations.
RUN_CTRL <- list(
  base = rbind(c(0.73, 3.54), c(-7.70, -14.22)),
  separation = rbind(c(4, 4), c(3, 3)),
  shared_fraction = c(0.962, 0.974),
  sd = rbind(c(6.98, 10.02), c(7.69, 10.24)),
  unsure = rbind(c(0.08, 0.03), c(0.003, 0.003)),
  rewrite = rbind(c(-0.15, -0.15), c(-0.2, -0.2)),
  b = array(c(0.4, 0.3, 0.3, 0.2, 0.35, 0.25, 0.3, 0.2), c(2, 2, 2)),
  w = array(c(0.25, 0.2, 0.20, 0.15, 0.25, 0.15, 0.20, 0.15), c(2, 2, 2))
)

simulate_run_counts <- function(pop, n_anchor, pars = RUN_CTRL) {
  pairs <- c(seq_len(n_anchor), pop$tp)
  n <- length(pairs)
  group <- pop$grp[pairs]
  x <- pop$x[pairs]
  dx <- c(rep(0, n_anchor), pop$xr - pop$x[pop$tp])
  true <- cbind(pop$state[pairs] > 1L, pop$state[pairs] == 3L)
  n_models <- ncol(pars$base)
  shared <- sweep(matrix(rnorm(n * 2), n, 2), 2, sqrt(pars$shared_fraction), "*")
  counts <- array(0L, dim = c(n, n_models, 2, 6))
  total <- cbind(c(rep(3L, n_anchor), rep(10L, length(pop$tp))),
                 c(rep(0L, n_anchor), rep(10L, length(pop$tp))))
  for (m in seq_len(n_models)) {
    independent <- sweep(matrix(rnorm(n * 2), n, 2), 2, sqrt(1 - pars$shared_fraction), "*")
    pair_effect <- sweep(shared + independent, 2, pars$sd[, m], "*")
    for (v in 1:2) {
      eta <- pair_effect
      for (q in 1:2) {
        eta[, q] <- eta[, q] + pars$base[q, m] + pars$separation[q, m] * true[, q] +
                    pars$b[q, group, m] * x
        if (v == 2) eta[, q] <- eta[, q] + pars$rewrite[q, m] + pars$w[q, group, m] * dx
      }
      yes <- rbinom(n, total[, v], plogis(eta[, 1]))
      q1_unsure <- rbinom(n, total[, v] - yes, pars$unsure[1, m])
      decisive <- yes - rbinom(n, yes, pars$unsure[2, m])
      conventional <- rbinom(n, decisive, plogis(eta[, 2]))
      counts[, m, v, ] <- cbind(total[, v], yes, q1_unsure, yes, decisive, conventional)
    }
  }
  list(pairs = pairs, counts = counts)
}

prepare_run_counts <- function(pop, keep, use, n_anchor) {
  if (is.null(pop$run_counts)) {
    return(list(M = 0L, RP = 0L, run_pair = rep(0L, length(keep)),
                run_counts = array(integer(0), dim = c(0, 0, 2, 6))))
  }
  panels <- pop$run_counts
  # When a design omits a rewrite, it also omits the added run-based reports on that pair.
  selected <- panels$pairs %in% c(seq_len(n_anchor), pop$tp[use])
  run_pair <- match(keep, panels$pairs[selected], nomatch = 0L)
  list(M = dim(panels$counts)[2], RP = sum(selected), run_pair = run_pair,
       run_counts = panels$counts[selected, , , , drop = FALSE])
}
