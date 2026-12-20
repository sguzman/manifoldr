{rustPlatform, pkg-config, openssl, src}: let
  manifest = builtins.fromTOML (builtins.readFile ../Cargo.toml);
in
  rustPlatform.buildRustPackage {
    pname = manifest.package.name;
    version = manifest.package.version;
    inherit src;
    cargoLock.lockFile = ../Cargo.lock;
    nativeBuildInputs = [pkg-config];
    buildInputs = [openssl];
    strictDeps = true;
    doCheck = true;
  }
