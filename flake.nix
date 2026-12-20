{
  description = "Manifoldr CLI and read-only MCP server";

  inputs.nixpkgs.url = "github:NixOS/nixpkgs/release-26.11";

  outputs = {self, nixpkgs}: let
    system = "x86_64-linux";
    pkgs = nixpkgs.legacyPackages.${system};
    manifoldr = pkgs.callPackage ./nix/package.nix {src = self;};
  in {
    packages.${system} = {
      default = manifoldr;
      inherit manifoldr;
    };
    checks.${system} = {
      package = manifoldr;
      mcp-smoke = pkgs.runCommand "manifoldr-mcp-smoke" {} ''
        ${pkgs.python3}/bin/python3 -B ${./nix/mcp-smoke.py} ${manifoldr}/bin/manifoldr
        touch "$out"
      '';
    };
    devShells.${system}.default = pkgs.mkShell {
      packages = with pkgs; [cargo rustc rustfmt clippy pkg-config openssl];
    };
  };
}
