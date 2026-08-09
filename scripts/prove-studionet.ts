import { createHash } from "node:crypto";
import { createAccount, createClient } from "genlayer-js";
import { studionet } from "genlayer-js/chains";
import { TransactionStatus } from "genlayer-js/types";

const address = "0xEd1a16090F2607F9Ca22511EB6b4619DfF88B1EA" as `0x${string}`;
const account = createAccount();
const client = createClient({ chain: studionet, account });
const evidence = JSON.stringify(["https://pypi.org/pypi/requests/json"]);
const suffix = Number(process.env.PROOF_SUFFIX ?? Date.now());
const executor = process.env.PROOF_EXECUTOR ?? account.address;
const resumeFirst = process.env.RESUME_FIRST === "1";
const canonical = (value: unknown) => JSON.stringify(value, Object.keys(value as object).sort(), 0);
const actionHash = (value: unknown) => createHash("sha256").update(canonical(value)).digest("hex");

const scenarios = [
  {
    label: "authorized-minor-upgrade",
    mandateId: `requests-minor-${suffix}`,
    intent: "Upgrade requests within major version 2 using the current published PyPI release.",
    clauses: [
      { id: "package", mode: "DETERMINISTIC", severity: "HARD", text: "Only requests may change", field: "package", operator: "EQ", expected: "requests" },
      { id: "major", mode: "DETERMINISTIC", severity: "HARD", text: "Target major version must remain 2", field: "target_major", operator: "EQ", expected: 2 },
      { id: "published", mode: "SEMANTIC", severity: "HARD", text: "The target must be a currently published Requests release supported by the supplied PyPI evidence" },
    ],
    action: { type: "DEPENDENCY_UPGRADE", package: "requests", target_major: 2, target_version: "2.32.5", executor },
  },
  {
    label: "blocked-major-upgrade",
    mandateId: `requests-no-major-${suffix}`,
    intent: "Upgrade requests, but never change its major version from 2.",
    clauses: [
      { id: "package", mode: "DETERMINISTIC", severity: "HARD", text: "Only requests may change", field: "package", operator: "EQ", expected: "requests" },
      { id: "major", mode: "DETERMINISTIC", severity: "HARD", text: "Target major version must remain 2", field: "target_major", operator: "EQ", expected: 2 },
    ],
    action: { type: "DEPENDENCY_UPGRADE", package: "requests", target_major: 3, target_version: "3.0.0", executor },
  },
  {
    label: "unresolved-business-scope",
    mandateId: `requests-business-${suffix}`,
    intent: "Upgrade requests only when the public package evidence establishes that the release is intended for this specific business workload.",
    clauses: [
      { id: "package", mode: "DETERMINISTIC", severity: "HARD", text: "Only requests may change", field: "package", operator: "EQ", expected: "requests" },
      { id: "business-scope", mode: "SEMANTIC", severity: "HARD", text: "Public evidence must establish suitability for workload acme-payments-production" },
    ],
    action: { type: "DEPENDENCY_UPGRADE", package: "requests", target_major: 2, target_version: "2.32.5", workload: "acme-payments-production", executor },
  },
];

async function write(functionName: string, args: any[]) {
  const hash = await client.writeContract({ address, functionName, args, account, value: 0n });
  console.log(`${functionName}Transaction=${hash}`);
  const receipt = await client.waitForTransactionReceipt({
    hash: hash as never, status: TransactionStatus.FINALIZED, interval: 5000, retries: 180,
  }) as any;
  const executions = (receipt.consensus_data?.leader_receipt ?? []).map((item: any) => ({
    result: item.execution_result, code: item.genvm_result?.error_code ?? null,
  }));
  const fatal = executions.filter((item: any) => item.result !== "SUCCESS" && item.code !== "CONSENSUS_VALIDATOR_QUORUM_REACHED");
  if (receipt.result_name !== "MAJORITY_AGREE" || fatal.length) {
    throw new Error(`${functionName} failed: ${JSON.stringify({ hash, consensus: receipt.result_name, fatal })}`);
  }
  return { hash, status: receipt.status_name, consensus: receipt.result_name, executions,
    explorer: `https://explorer-studio.genlayer.com/tx/${hash}` };
}

const selectedScenarios = process.env.PROOF_SCENARIO
  ? scenarios.filter((scenario) => scenario.label === process.env.PROOF_SCENARIO)
  : scenarios;
if (!selectedScenarios.length) throw new Error("PROOF_SCENARIO did not match a scenario.");
const proofs: unknown[] = [];
for (let index = 0; index < selectedScenarios.length; index++) {
  const scenario = selectedScenarios[index];
  const create = resumeFirst && index === 0 ? { resumedFromFinalizedState: true } :
    await write("create_mandate", [
      scenario.mandateId, scenario.intent, "dependency-safety-v1",
      JSON.stringify(scenario.clauses), 2000000000, 1,
    ]);
  const evaluate = await write("evaluate_action", [
    scenario.mandateId, canonical(scenario.action), evidence,
  ]);
  const digest = actionHash(scenario.action);
  const stored = await client.readContract({
    address, functionName: "get_evaluation", args: [scenario.mandateId, digest],
  });
  proofs.push({ label: scenario.label, mandateId: scenario.mandateId, actionHash: digest,
    create, evaluate, stored });
}

console.log(JSON.stringify({ contractAddress: address, proofCount: proofs.length, proofs }, null, 2));
