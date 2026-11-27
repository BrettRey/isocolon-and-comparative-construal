# Fake-data stage 2: simulated codes through the coded-sample analysis module
# (analysis/coded-sample-2026-11-26/coded_fit.R), the code the real codes will go through.
#
# Uses the real round-2 pairs, their whole-unit scores, construction markers, genres and
# batches, and candidate terms scored by the real scorer (sim_candidates.py ->
# score_terms.py; cache/scored/). No round-2 codes are read.
#
# Each draw:
#   1. truth: opposition O ~ Bern(0.5); conventional antonymy L | O with
#      logit P = a + beta * z + genre effect (sd 0.5) + delta * size, z = standardized
#      whole-unit length+syntax balance, size = standardized log mean unit length, a set so
#      P(L | O) is about 0.14;
#   2. two coders see O and L with error (scenario rates below), answer Q4 ("unsure" at a
#      small rate for coder A), Q5 (tied to the text markers, with coder-specific error) and
#      Q6 (random; descriptives only);
#   3. each coder names terms in her style by class (stage 1 rates), and about one narrow
#      and one wide linking-only term per coder are planted among her "only in context" items;
#   4. fits: every per-coder arm on the fixed list with glm (fast stand-in for the brms fit);
#      brms on the primary whole-unit arms, the clause arm and the size-controlled arm; the
#      pooled two-coder error model on both whole-unit measures.
# Scenarios: S1 independent errors at the stage 1 rates; S2 errors correlated between coders;
# S3 error rates away from the pooled model's prior centres; S4 reports of "opposites" rising
# with balance (form-biased) at beta = 0; S5 antonyms in shorter units at beta = 0.
#
# Run from the project root:
#   Rscript analysis/fake-data-2026-11-26/sim_stage2.R smoke      # full grid once, brms + pooled
#   Rscript analysis/fake-data-2026-11-26/sim_stage2.R run [scale] # the draws (scale multiplies draw counts)
#   Rscript analysis/fake-data-2026-11-26/sim_stage2.R newarms     # arms added after stage 2 (below)
#   Rscript analysis/fake-data-2026-11-26/sim_stage2.R acc2        # pooled SD 2 arm on stage 2's draws
#   Rscript analysis/fake-data-2026-11-26/sim_stage2.R oracle      # S3 with priors at the true rates
#
# The stage 2 draws ran on the 34-arm list of 26 November; arms added to cf_arms() since then
# (exploratory arms and the pooled accuracy-prior arm) are left out of ARMS below so a rerun
# reproduces those results. "newarms" exercises them on its own.

suppressPackageStartupMessages(library(parallel))
source("analysis/coded-sample-2026-11-26/coded_fit.R")
here <- "analysis/fake-data-2026-11-26"
args <- commandArgs(trailingOnly = TRUE)
MODE <- if (length(args)) args[1] else "smoke"
SCALE <- if (length(args) > 1) as.numeric(args[2]) else 1
CORES <- 8
SIM_SETTINGS <- list(chains = 2, iter = 1000, adapt_delta = 0.95, seed = 1)

pairs_all <- read.delim(file.path(here, "cache/scored/pairs.tsv"), stringsAsFactors = FALSE)
cand <- read.delim(file.path(here, "cache/scored/spans.tsv"), stringsAsFactors = FALSE, na.strings = "")
cand <- cand[cand$status != "unmatched", ]
items <- sort(unique(cand$item_id[cand$style == "word"]))
pairs <- pairs_all[pairs_all$item_id %in% items, ]
P <- cf_prepare_pairs(pairs)
N <- nrow(P)
z <- P$zunit_lensyn
size <- P$zlog_size
gi <- as.integer(P$genre)
cand$key <- paste(cand$item_id, cand$style, cand$variant)
cu <- unique(cand[, c("item_id", "style", "variant", "key")])
cand_by_item_style <- split(cu, paste(cu$item_id, cu$style))
cand_rows <- split(cand, cand$key)

BASE <- list(
  A = list(sensO = 0.85, specO = 0.82, sensL = 0.60, specL = 0.98, q4u = 0.04, q5err = 0.25,
           conv = c(word = 0.72, short = 0.28), ctx = c(word = 0.47, short = 0.44, whole = 0.09)),
  B = list(sensO = 0.72, specO = 0.84, sensL = 0.85, specL = 0.88, q4u = 0, q5err = 0.35,
           conv = c(word = 0.61, short = 0.11, whole = 0.28), ctx = c(whole = 0.93, long = 0.07)))
OFF <- BASE  # S3: rates away from the pooled model's prior centres
OFF$A[c("sensO", "specO", "sensL", "specL")] <- list(0.62, 0.70, 0.40, 0.995)
OFF$B[c("sensO", "specO", "sensL", "specL")] <- list(0.55, 0.92, 0.95, 0.80)

# draws: glm grid; bayes: draws that also get brms and the pooled model (the first ones)
SCEN <- list(
  S1 = list(coders = BASE, corr = 0, form = 0, delta = 0, betas = c(0, 0.75, 1.5)),
  S2 = list(coders = BASE, corr = 0.3, form = 0, delta = 0, betas = c(0, 1.5)),
  S3 = list(coders = OFF, corr = 0, form = 0, delta = 0, betas = c(0, 1.5)),
  S4 = list(coders = BASE, corr = 0, form = 0.6, delta = 0, betas = 0),
  S5 = list(coders = BASE, corr = 0, form = 0, delta = -0.75, betas = 0))
N_GLM <- function(beta) if (beta == 0) 1000 else 500
N_BAYES <- function(beta) if (beta == 0) 300 else 200

pick_terms <- function(item, style) {
  s <- cand_by_item_style[[paste(item, style)]]
  if (is.null(s)) s <- cand_by_item_style[[paste(item, "word")]]
  s$key[sample.int(nrow(s), 1)]
}

q5_true <- function(frame) ifelse(frame %in% c("negation", "instead_rather"), "rejected",
                           ifelse(frame == "than", "scale", "contrast"))
Q5_ANSWERS <- c("rejected", "scale", "contrast", "despite", "difference", "unsure")

simulate <- function(sc, beta) {
  u <- rnorm(max(gi), 0, 0.5)[gi]
  a <- uniroot(function(a) mean(plogis(a + beta * z + u + sc$delta * size)) - 0.14, c(-15, 10))$root
  O <- rbinom(N, 1, 0.5)
  L <- rbinom(N, 1, plogis(a + beta * z + u + sc$delta * size))
  truth <- O == 1 & L == 1
  w <- rbinom(N, 1, sc$corr) == 1  # S2: pairs that mislead both coders
  codes <- list(); spans <- list()
  for (cn in names(sc$coders)) {
    p <- sc$coders[[cn]]
    yes <- ifelse(O == 1, rbinom(N, 1, p$sensO), rbinom(N, 1, 1 - p$specO)) == 1
    pc <- ifelse(truth, p$sensL, 1 - p$specL)
    pc <- ifelse(w & truth, pc * 0.5, ifelse(w & !truth, pmin(1, pc * 3), pc))
    if (sc$form != 0) pc <- plogis(qlogis(pc) + sc$form * z)
    conv <- rbinom(N, 1, pc) == 1
    q4 <- ifelse(conv, "opposites", "context")
    q4[yes & runif(N) < p$q4u] <- "unsure"
    use <- q5_true(as.character(P$frame))
    err <- runif(N) < p$q5err
    use[err] <- sample(Q5_ANSWERS, sum(err), TRUE)
    cd <- data.frame(coder = cn, batch = P$batch, item_id = P$item_id, opposition = ifelse(yes, "yes", "no"),
                     opposites_alone = ifelse(yes, q4, ""), use = ifelse(yes, use, ""),
                     classical_antithesis = ifelse(yes, sample(c("yes", "no"), N, TRUE, c(0.3, 0.7)), ""),
                     stringsAsFactors = FALSE)
    keys <- character(N)
    for (i in which(yes)) {
      wts <- if (q4[i] == "opposites") p$conv else p$ctx
      keys[i] <- pick_terms(P$item_id[i], sample(names(wts), 1, prob = wts))
    }
    ctx <- which(yes & q4 == "context")
    for (st in c("link", "link_wide")) {  # about one of each per coder
      ok <- ctx[vapply(P$item_id[ctx], function(it) !is.null(cand_by_item_style[[paste(it, st)]]), logical(1))]
      if (length(ok)) { i <- ok[sample.int(length(ok), 1)]; keys[i] <- pick_terms(P$item_id[i], st); ctx <- setdiff(ctx, i) }
    }
    sp <- do.call(rbind, cand_rows[keys[yes]])
    sp$coder <- cn
    codes[[cn]] <- cd
    spans[[cn]] <- sp
  }
  list(codes = do.call(rbind, codes), spans = do.call(rbind, spans), n_true = sum(truth), n_true_opp = sum(O),
       truth = truth)
}

ARMS <- cf_arms()
NEW_ARMS <- ARMS[ARMS$status == "exploratory" | ARMS$prior == "acc2", ]
ARMS <- ARMS[!ARMS$id %in% NEW_ARMS$id, ]  # the stage 2 list
GLM_ARMS <- ARMS[ARMS$model != "pooled" & ARMS$prior == "primary", ]
BRMS_ARMS <- ARMS[ARMS$id %in% c("P_unit_composite", "P_unit_lensyn", "S_clause_lensyn_A", "S_unit_lensyn_size"), ]
POOLED_ARMS <- ARMS[ARMS$id %in% c("P_pooled_unit_composite", "P_pooled_unit_lensyn"), ]

one_draw <- function(sname, beta, draw, bayes = TRUE) {
  # one seed per scenario x beta x draw (draw < 10,000)
  seed <- 20261126L + 100000L * match(sname, names(SCEN)) + 10000L * as.integer(round(beta * 4)) + as.integer(draw)
  set.seed(seed)
  sim <- simulate(SCEN[[sname]], beta)
  st <- SIM_SETTINGS; st$seed <- seed
  stb <- st; stb$iter <- 2000  # brms is cheap: longer chains
  t0 <- Sys.time()
  parts <- list(cf_run(sim$codes, pairs, sim$spans, GLM_ARMS, models = "glm", settings = st))
  if (bayes) parts <- c(parts, list(cf_run(sim$codes, pairs, sim$spans, BRMS_ARMS, models = "brms", settings = stb),
                                    cf_run(sim$codes, pairs, sim$spans, POOLED_ARMS, settings = st)))
  r <- rbind_fill(parts)
  r$scenario <- sname; r$beta <- beta; r$draw <- draw
  r$n_true <- sim$n_true; r$secs <- as.numeric(Sys.time() - t0, units = "secs")
  r
}

rbind_fill <- function(lst) {
  cols <- unique(unlist(lapply(lst, names)))
  do.call(rbind, lapply(lst, function(x) { x[setdiff(cols, names(x))] <- NA; x[cols] }))
}

# warm the compiled models before forking
invisible(cf_brms_template("primary", SIM_SETTINGS)); invisible(cf_brms_template("wide", SIM_SETTINGS))
invisible(cf_pooled_model())

if (MODE == "smoke") {
  set.seed(20261126)
  sim <- simulate(SCEN$S1, 0.75)
  t0 <- Sys.time()
  fits <- rbind_fill(list(cf_run(sim$codes, pairs, sim$spans, ARMS, models = c("brms", "glm"), settings = SIM_SETTINGS)))
  cat("smoke: full grid", nrow(fits), "fits in", format(Sys.time() - t0), "\n")
  write.table(fits, file.path(here, "results/stage2_smoke_fits.tsv"), sep = "\t", row.names = FALSE, quote = FALSE)
  desc <- cf_descriptives(sim$codes, pairs, sim$spans)
  sink(file.path(here, "results/stage2_smoke_descriptives.txt")); print(desc); print(CF_NOT_IMPLEMENTED); sink()
  print(fits[is.na(fits$est), c("arm", "coder", "model", "msg")])
  print(head(fits[, c("arm", "coder", "model", "left_out", "n", "n_conv", "est", "lo", "hi", "rhat", "ndiv")], 30))
  quit(save = "no")
}

# ---- arms added after stage 2: WordNet, no trimming, pooled accuracy priors SD 2, refit rule.
# The WordNet flags on the simulated terms are real WordNet results on words from the real
# pairs, so beside the balance scores they'd be a partial look at the outcome. They're replaced
# here by simulated flags, drawn from the simulated truth at assumed rates (WN_RATES), and the
# real flags are never fitted. Plumbing only: these rates are invented, so nothing here
# estimates the WordNet arms' power.
WN_RATES <- list(terms = c(hit = 0.6, false = 0.05), heads = c(hit = 0.5, false = 0.03), units = c(hit = 0.6, false = 0.05))
sim_wordnet <- function(sim, pairs) {
  tr <- setNames(sim$truth, P$item_id)
  for (k in c("terms", "heads")) {
    key <- paste(sim$spans$coder, sim$spans$item_id)
    ukey <- unique(key)
    p <- ifelse(tr[sub(".* ", "", ukey)], WN_RATES[[k]][["hit"]], WN_RATES[[k]][["false"]])
    f <- setNames(rbinom(length(ukey), 1, p), ukey)
    sim$spans[[paste0("wn_", k)]] <- ifelse(sim$spans$status == "scored", f[key], NA)
  }
  pairs$wn_units <- rbinom(nrow(pairs), 1, ifelse(tr[pairs$item_id], WN_RATES$units[["hit"]], WN_RATES$units[["false"]]))
  list(sim = sim, pairs = pairs)
}
if (MODE == "newarms") {
  set.seed(20261127)
  sim <- simulate(SCEN$S1, 0.75)
  w <- sim_wordnet(sim, pairs)
  fits <- rbind_fill(list(cf_run(w$sim$codes, w$pairs, w$sim$spans, NEW_ARMS, models = c("brms", "glm"), settings = SIM_SETTINGS)))
  # the blank-flag path (no nltk, or the unit flag still sealed): every WordNet arm returns no rows
  blank <- sim$spans; blank$wn_terms <- NA; blank$wn_heads <- NA
  pb <- pairs; pb$wn_units <- NA
  nb <- cf_run(sim$codes, pb, blank, NEW_ARMS[NEW_ARMS$outcome != "q4", ], models = "glm", settings = SIM_SETTINGS)
  # the refit rule: chains far too short, so the first fit is flagged and refit under CF_REFIT
  rf <- cf_run(sim$codes, pairs, sim$spans, cf_arms()[cf_arms()$id == "P_unit_composite", ], models = "brms",
               settings = list(chains = 2, iter = 40, adapt_delta = 0.8, seed = 1, refit = TRUE))
  smoke <- rbind_fill(list(cbind(check = "fit", fits), cbind(check = "blank flags", nb), cbind(check = "refit", rf)))
  write.table(smoke, file.path(here, "results/newarms_smoke_fits.tsv"), sep = "\t", row.names = FALSE, quote = FALSE)
  print(smoke[, intersect(c("check", "arm", "coder", "model", "n", "n_conv", "est", "lo", "hi", "rhat", "ndiv", "refit", "problem", "msg"), names(smoke))])
  sink(file.path(here, "results/newarms_smoke_descriptives.txt"))
  d <- cf_descriptives(w$sim$codes, w$pairs, w$sim$spans); print(d[c("wordnet_by_q4", "wordnet_units")]); sink()
  # glm draws on the per-coder new arms (and the unit arm) under S1 at beta 0 and 1.5 and under S4
  GLM_NEW <- NEW_ARMS[NEW_ARMS$model != "pooled", ]
  one_new <- function(sname, beta, draw) {
    seed <- 20261127L + 100000L * match(sname, names(SCEN)) + 10000L * as.integer(round(beta * 4)) + as.integer(draw)
    set.seed(seed)
    w <- sim_wordnet(simulate(SCEN[[sname]], beta), pairs)
    r <- cf_run(w$sim$codes, w$pairs, w$sim$spans, GLM_NEW, models = "glm", settings = SIM_SETTINGS)
    r$scenario <- sname; r$beta <- beta; r$draw <- draw
    r
  }
  grid <- list(c("S1", 0), c("S1", 1.5), c("S4", 0))
  res <- rbind_fill(lapply(grid, function(g) rbind_fill(mclapply(1:500, function(d) one_new(g[1], as.numeric(g[2]), d), mc.cores = CORES))))
  res$ok <- !is.na(res$est)
  summ <- do.call(rbind, lapply(split(res, list(res$scenario, res$beta, res$arm, res$coder), drop = TRUE), function(x) {
    o <- x[x$ok, ]
    data.frame(scenario = x$scenario[1], beta = x$beta[1], arm = x$arm[1], coder = x$coder[1], draws = nrow(x),
               fits = nrow(o), mean_est = mean(o$est), mcse_mean = sd(o$est) / sqrt(nrow(o)),
               detect = mean(o$lo > 0), wrong_dir = mean(o$hi < 0), n_conv = mean(o$n_conv), n = mean(o$n))
  }))
  write.table(summ, file.path(here, "results/newarms_glm_summary.tsv"), sep = "\t", row.names = FALSE, quote = FALSE)
  print(summ, digits = 3)
  quit(save = "no")
}

# ---- the pooled accuracy-prior arm on stage 2's own draws (same seeds as one_draw, so the
# simulated data match draw for draw and the SD 1 fits can be read from the stage 2 files)
if (MODE == "acc2") {
  ACC2 <- NEW_ARMS[NEW_ARMS$prior == "acc2", ]
  grid <- list(c("S1", 0), c("S1", 1.5), c("S3", 1.5))
  res <- rbind_fill(lapply(grid, function(g) rbind_fill(mclapply(1:100, function(d) {
    sname <- g[1]; beta <- as.numeric(g[2])
    seed <- 20261126L + 100000L * match(sname, names(SCEN)) + 10000L * as.integer(round(beta * 4)) + as.integer(d)
    set.seed(seed)
    sim <- simulate(SCEN[[sname]], beta)
    st <- SIM_SETTINGS; st$seed <- seed
    r <- cf_run(sim$codes, pairs, sim$spans, ACC2, settings = st)
    r$scenario <- sname; r$beta <- beta; r$draw <- d; r$n_true <- sim$n_true  # checked against stage 2
    r
  }, mc.cores = CORES, mc.preschedule = FALSE))))
  write.table(res, file.path(here, "results/newarms_acc2_draws.tsv"), sep = "\t", row.names = FALSE, quote = FALSE)
  quit(save = "no")
}

# ---- the pooled model under S3 with its accuracy priors centred on S3's true rates (SD 1), on
# stage 2's own S3 draws: is S3's failure the prior centres, or the information in the codes?
# Draws 1-3 are also refit at the registered centres, to check that the model's new data
# inputs leave those fits as they were in stage 2.
if (MODE == "oracle") {
  centre <- function(p) c(fa = qlogis(1 - p$specO), dsens = qlogis(p$sensO) - qlogis(1 - p$specO),
                          fc = qlogis(1 - p$specL), dconv = qlogis(p$sensL) - qlogis(1 - p$specL))
  mu <- sapply(OFF[c("A", "B")], centre)  # rows: parameters; columns: coders A, B
  mu <- lapply(setNames(rownames(mu), rownames(mu)), function(k) unname(mu[k, ]))
  print(mu)
  res <- rbind_fill(mclapply(1:100, function(d) {
    seed <- 20261126L + 100000L * match("S3", names(SCEN)) + 10000L * 6L + as.integer(d)  # beta 1.5
    set.seed(seed)
    sim <- simulate(SCEN$S3, 1.5)
    st <- SIM_SETTINGS; st$seed <- seed
    rows <- lapply(seq_len(nrow(POOLED_ARMS)), function(k) {
      arm <- POOLED_ARMS[k, ]
      r <- list(cbind(arm = arm$id, centres = "true S3 rates", cf_fit_pooled(sim$codes, P, arm, st, prior_mu = mu)))
      if (d <= 3) r <- c(r, list(cbind(arm = arm$id, centres = "registered", cf_fit_pooled(sim$codes, P, arm, st))))
      rbind_fill(r)
    })
    r <- rbind_fill(rows)
    r$scenario <- "S3"; r$beta <- 1.5; r$draw <- d; r$n_true <- sim$n_true
    r
  }, mc.cores = CORES, mc.preschedule = FALSE))
  write.table(res, file.path(here, "results/newarms_oracle_draws.tsv"), sep = "\t", row.names = FALSE, quote = FALSE)
  quit(save = "no")
}

# ---- timing: a handful of draws per model
if (MODE == "time") {
  for (b in c(FALSE, TRUE)) {
    t0 <- Sys.time()
    r <- mclapply(1:8, function(d) one_draw("S1", 0.75, 9000 + d, bayes = b), mc.cores = CORES)
    el <- as.numeric(Sys.time() - t0, units = "secs")
    r <- rbind_fill(r)
    cat(if (b) "glm grid + brms + pooled" else "glm grid only", ": 8 draws on 8 cores in", round(el, 1),
        "s; mean single-draw time", round(mean(unique(r$secs)), 1), "s\n")
    if (b) print(aggregate(secs ~ model, data = data.frame(model = r$model, secs = r$secs), FUN = length))
  }
  quit(save = "no")
}

# ---- the draws, one scenario x beta at a time, in chunks, each written as it finishes
OUT_COLS <- c("scenario", "beta", "draw", "arm", "status", "coder", "model", "left_out", "n", "n_conv", "n_ctx",
              "est", "mean", "sd", "lo", "hi", "rhat", "ndiv", "msg",
              paste0(rep(c("sensO_", "specO_", "sensL_", "specL_"), 2), rep(c("A", "B"), each = 4)),
              "n_true", "secs")
logf <- file.path(here, "results/stage2_run.log")
cat(format(Sys.time()), "start; scale", SCALE, "\n", file = logf, append = TRUE)
for (s in names(SCEN)) {
  for (b in SCEN[[s]]$betas) {
    out <- file.path(here, sprintf("results/stage2_draws_%s_b%s.tsv", s, b))
    ng <- round(N_GLM(b) * SCALE); nb <- round(N_BAYES(b) * SCALE)
    done <- if (file.exists(out)) unique(read.delim(out)$draw) else integer(0)
    todo <- setdiff(seq_len(ng), done)
    for (chunk in split(todo, ceiling(seq_along(todo) / 200))) {
      t0 <- Sys.time()
      res <- mclapply(chunk, function(d) tryCatch(one_draw(s, b, d, bayes = d <= nb),
                        error = function(e) data.frame(scenario = s, beta = b, draw = d, msg = conditionMessage(e))),
                      mc.cores = CORES, mc.preschedule = FALSE)
      res <- rbind_fill(res)
      res[setdiff(OUT_COLS, names(res))] <- NA
      res <- res[OUT_COLS]
      write.table(res, out, sep = "\t", row.names = FALSE, quote = FALSE, append = file.exists(out),
                  col.names = !file.exists(out))
      cat(format(Sys.time()), s, "beta", b, "draws", min(chunk), "-", max(chunk), "in",
          round(as.numeric(Sys.time() - t0, units = "secs")), "s\n", file = logf, append = TRUE)
    }
  }
}
cat(format(Sys.time()), "done\n", file = logf, append = TRUE)
