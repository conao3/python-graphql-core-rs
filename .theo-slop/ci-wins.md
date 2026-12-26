# CI execution time

## One measured opportunity in CI.yml, job lint

Cache compiled Cargo dependencies for Clippy. The job has no explicit cache. In the Linux Cloud VM with Rust 1.101.0 and registry sources already fetched, an empty debug target took 13.626 s. Reusing dependencies with only the project artifacts removed took 0.355 s. The gross execution saving is **13.271 s** per comparable hit, excluding queue time. This single local comparison excludes cache transfer and extraction. A hosted hit saves time only if overhead stays below that margin.

```bash
time cargo clippy --locked --all-targets -- -D warnings
cargo clean -p graphql-core-rs --profile dev
time cargo clippy --locked --all-targets -- -D warnings
```

Key by runner OS, architecture, Rust toolchain, Python environment and Cargo.lock. Measure restore and save costs on the runner before adopting. No workflow edits or action lock updates.

## Other checks

CI.yml cancels superseded PR runs. ci-macos.yml runs on schedule or dispatch. release.yml serializes manual releases. All jobs have timeouts. None uses Nix, forced single-job builds or explicit source installs of CI tools. Wheel builds target distinct platforms and tests install the built wheel without dependencies. Maturin jobs have no explicit Cargo cache configuration. No cross-platform savings are inferred from lint.

Release checks the sdist before tagging and rebuilds it with the Linux wheels for publication. Reuse would require shipping and verifying the checked artifact across jobs. No measured saving is assigned to that change.
