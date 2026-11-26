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
  list(codes = do.call(rbind, codes), spans = do.call(rbind, spans), n_true = sum(truth), n_true_opp = sum(O))
}

ARMS <- cf_arms()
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
