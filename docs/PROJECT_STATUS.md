# Project status

The [first public release](https://morris-ai.pages.dev/) is live at revision 674dbf9. Both a complete 52-turn local game and an 18-turn game against Master passed on production Chrome 159. The first screenshot review caught a grid sizing problem that left stone elements too small. Explicit grid tracks fixed it. Browser automation now checks the stone widths while the board is visible. [Deployment and reproduction](DEPLOYMENT.md).

E01–E05 established reference controls, splits, classical search and supervised pilots. The 1,358-byte quantized v24 and 168-byte linear model advance to more tests. Weights remain research-only until a candidate is selected and reviewed.

30 December 2026. M0 through M2B accepted. Baseline 842f6e12653e31ebe76c1c6aa3872bb4ae35e53d pushed to private main. A subset of private evidence and reports stays local by design. The campaign [plan](MASTER_PLAN.md) governs M3–M15.

Initial host snapshot was 74.96 GiB free SSD, 3,814 MiB RAM available of 15,676 MiB. The RTX 3050 Laptop had 6,005 MiB free VRAM. Recheck before substantial jobs. No acquisition work required.

Local research uses CPython 3.12.5, the existing MSVC builds, and Node 24.12. The installed egwy7 MIT notice is preserved in [EGWY7_LICENSE.txt](EGWY7_LICENSE.txt). Two teacher installations are available outside the workspace. Neither is a product dependency.
