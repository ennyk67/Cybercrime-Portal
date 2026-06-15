import { network } from "hardhat";
import fs from "fs";
import path from "path";
import { fileURLToPath } from "url";

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);

async function main() {
  const { viem } = await network.connect();
  const contract = await viem.deployContract("EvidenceRegistry");
  console.log("EvidenceRegistry deployed to:", contract.address);
  fs.writeFileSync(path.join(__dirname, "contract_address.txt"), contract.address);
  console.log("Address saved to blockchain/contract_address.txt");
}

main().catch((error) => {
  console.error(error);
  process.exit(1);
});