undefined

## 11.4 UMRP-consented node-package acquisition/publication (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The Batch F package lifecycle now has a concrete acquisition/publication component. `build_comfyui_node_set_consent_review()` converts the pre-install Runtime/node-set binding into the existing UMRP `RuntimeConsentReview` shape. Its persisted one-use identity uses the composite binding fingerprint, so the approval covers both the exact signed Runtime candidate and exact node-package dependency plan. Review output includes package IDs, versions, package fingerprints, immutable source revisions, licenses, provenance, file counts and byte counts.

`ComfyUINodePackageSetInstaller.install_approved()` accepts only an exact reviewed/current review pair and consumes the existing `RuntimeConsentDecisionStore` approval before network acquisition. It fetches each declared file from the exact GitHub repository and immutable source revision, rejects redirects, and checks exact size and SHA-256 before staging. The staged package trees are published as immutable package-ID directories using atomic per-package renames under a cross-process store lock. Existing package directories are reused only after exact verifier measurement. Final closure measurement must equal the pre-consented plan and Runtime/node-set binding.

This is package-file acquisition/publication only. It does not execute/import Custom Nodes, run prestartup scripts, launch ComfyUI, activate a Runtime, or provide OS process isolation. It is not yet connected to the public review/decision/operation API or application bootstrap. No package records are populated and no image/video Driver is registered. macOS Helper/XPC isolation remains a hard gate before Python execution.
