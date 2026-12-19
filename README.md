<p align="center">
  <img src="assets/banner.png" alt="Roberto Barbosa, Backend Developer, in gold on dark marble" width="100%"/>
</p>

<table align="center">
  <tr>
    <td align="center" colspan="2">
      <a href="https://robertobarbosa-rc.netlify.app/"><img src="https://img.shields.io/badge/Portfolio-000000?style=for-the-badge&logo=googlechrome&logoColor=white" alt="Portfolio"/></a>
      <a href="https://linkedin.com/in/robertobarbosa-rc"><img src="https://img.shields.io/badge/LinkedIn-000000?style=for-the-badge&logo=data:image/svg%2bxml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHZpZXdCb3g9IjAgMCAyNCAyNCI+PHJlY3QgeD0iMiIgeT0iMiIgd2lkdGg9IjIwIiBoZWlnaHQ9IjIwIiByeD0iMyIgZmlsbD0iI2ZmZiIvPjxwYXRoIGQ9Ik02LjUgOS41aDIuNlYxOEg2LjV6TTcuOCA1LjZhMS41IDEuNSAwIDEgMSAwIDMgMS41IDEuNSAwIDAgMSAwLTN6TTEwLjkgOS41aDIuNXYxLjJjLjQtLjcgMS4zLTEuNCAyLjYtMS40IDIuNyAwIDMuMiAxLjggMy4yIDQuMVYxOGgtMi42di00YzAtMSAwLTIuMi0xLjQtMi4ycy0xLjYgMS4xLTEuNiAyLjFWMThoLTIuN3oiIGZpbGw9IiMwMDAiLz48L3N2Zz4=" alt="LinkedIn"/></a>
      <a href="mailto:robertobarbosa.osg@gmail.com"><img src="https://img.shields.io/badge/Gmail-000000?style=for-the-badge&logo=gmail&logoColor=white" alt="Gmail"/></a>
      <a href="https://github.com/RobertoBarbosa-AurTTY?tab=repositories"><img src="https://img.shields.io/badge/Repos-000000?style=for-the-badge&logo=github&logoColor=white" alt="Repositories"/></a>
    </td>
  </tr>
  <tr>
    <td colspan="2"><h3>Backend engineering, amplified with AI.</h3></td>
  </tr>
  <tr>
    <td width="62%">
      <p><strong>Backend Developer</strong> · TypeScript at Carajás Home Center</p>
      <p>Based in Maceió, Brazil, I build <strong>integration services, scheduled data pipelines and APIs</strong> in <strong>TypeScript</strong>, with working experience in <strong>Java</strong> and <strong>Python</strong>.</p>
      <p>I treat <strong>AI as part of the engineering toolchain</strong>: besides working daily with <strong>Claude Code</strong>, I build the tooling around it, <strong>Phoenix A</strong> (terminal chat UI) and <strong>PhoenixOS-WSL</strong> (AI-first WSL distro), and keep the same bar for every change, whoever wrote it: reviewed, tested and understood.</p>
    </td>
    <td align="center" width="38%">
      <img src="assets/mascot.webp" alt="Orange pixel mascot extruded into 3D voxels, spinning" width="360"/>
    </td>
  </tr>
</table>

<p align="center">
  <img src="https://skillicons.dev/icons?i=ts,java,py,dart,nodejs,bun,express,nextjs,react,flutter,mysql,postgres,redis,aws,docker,grafana,linux,git&perline=18" alt="Tech stack"/>
</p>

---

### Featured: my AI + WSL stack

<table>
  <tr>
    <td width="50%" valign="top">
      <h4><a href="https://github.com/RobertoBarbosa-AurTTY/phoenix-a">Phoenix A</a></h4>
      <p>A terminal chat UI for Claude Code, made for day-to-day backend work.</p>
      <a href="https://github.com/RobertoBarbosa-AurTTY/phoenix-a">
        <img src="https://raw.githubusercontent.com/RobertoBarbosa-AurTTY/phoenix-a/main/docs/screenshots/08-boas-vindas.png" alt="Phoenix A welcome screen with Lume, the pixel-art anglerfish mascot" width="100%"/>
      </a>
      <ul>
        <li>DeepClaude economy mode: plain Claude until 70% of the weekly plan, then Claude decides and reviews while DeepSeek does the cheap work</li>
        <li>One backend per tab: Claude, Grok, paid DeepSeek or a free DeepSeek pool of 400 requests a day</li>
        <li>Inline code editing inside the bubble, with undo of a turn</li>
        <li>Logs panel with clickable stack traces; LGPD filter that masks secrets and personal data before sending</li>
      </ul>
      <sub>TypeScript · Bun · Ink</sub>
    </td>
    <td width="50%" valign="top">
      <h4><a href="https://github.com/RobertoBarbosa-AurTTY/PhoenixOS-WSL">PhoenixOS-WSL</a></h4>
      <p>Arch Linux for WSL2, built for AI-first development.</p>
      <ul>
        <li>Claude Code / opencode preconfigured</li>
        <li>Agent memory in Obsidian</li>
        <li>Terminal dashboard that surfaces production errors (Dozzle) and slow endpoints (Grafana)</li>
      </ul>
      <sub>Bash · Python · Arch Linux</sub>
    </td>
  </tr>
</table>

---

### Experience

**Backend Developer — [Carajás Home Center](https://www.carajas.com.br/)** · *Current*
<br/><sub>Home-improvement retailer, Northeast Brazil · TypeScript, Node.js, Bun, MySQL, Oracle, Redis, AWS S3</sub>

- Build and maintain the integration layer between the company's ERP, e-commerce and logistics systems
- Develop marketplace integrations with **VTEX** and **AnyMarket** for orders, catalog and product images
- Automate fiscal document workflows with **SEFAZ** (NF-e / DF-e retrieval and reprocessing, XML signing, SOAP)
- Run scheduled jobs and batch pipelines with overlap protection, retries and structured logging persisted to the database
- Improve production reliability: call-site error handling, memory profiling of long-running processes and monitoring/ticketing integrations
- Expose validated, documented REST APIs (Zod, OpenAPI/Swagger)

**Founder & Developer — BuildFlow System** · *Independent*

- Designed and built, solo, a business-management and logistics ERP licensed to local businesses and **used in production**

**Earlier — Distribution Center operations**

- Hands-on experience in large-scale logistics, which shapes how I model warehouse, delivery and inventory problems in software

---

### AI-Assisted Engineering

WSL is the base, Phoenix is the interface, and Obsidian memory plus MCP integrations sit between them.

- **Claude Code** for planning, refactoring, code review and production debugging
- **Custom agents, skills and slash commands**: log triage that groups production errors and separates real bugs from noise; commit messages generated from the diff
- **Persistent agent memory** (session logs, handoffs, project maps) so context carries across sessions
- **MCP and tool integrations** connecting agents to logs (Dozzle), metrics (Grafana) and the codebase
- **Multi-model routing on a budget**: Claude for decisions and review, DeepSeek for summaries, extraction and well-scoped patches tested in a git worktree, switched on by plan usage

---

### Selected Projects

| Project | Description |
|:--|:--|
| [**BuildFlow API**](https://github.com/RobertoBarbosa-AurTTY/erp-buildflow-api-rest) | REST API behind BuildFlow: MVC with file-based routing, zod-validated requests and responses, OpenAPI 3.1 / Swagger generated from the same schemas, JWT roles and integration tests on a separate database. [Live Swagger](https://buildflow-api-6xt4.onrender.com/docs). <br/><sub>TypeScript · Node.js · Express 5 · PostgreSQL · zod · Docker</sub> |
| [**BuildFlow ERP**](https://github.com/RobertoBarbosa-AurTTY/erp_buildflow_nextjs) | ERP for building-material stores: full-screen POS, inventory with warehouse addressing, NF-e XML import, payables/receivables, cash flow and an AI assistant. CI on GitHub Actions. <br/><sub>TypeScript · Next.js · React · Netlify</sub> |
| [**freebsd-bspwm**](https://github.com/RobertoBarbosa-AurTTY/freebsd-bspwm-aurtty) | Reproducible FreeBSD 14/15 post-install that turns a clean system into a bspwm workstation for development, networking and security, with databases in jails and rollback-safe updates. <br/><sub>POSIX sh · FreeBSD · GPL-3.0</sub> |
| [**sofadeck**](https://github.com/RobertoBarbosa-AurTTY/sofadeck) | Control your Linux PC from the couch: the phone becomes its speaker, touchpad, keyboard and gamepad. No app, no cloud, one Python file. <br/><sub>Python · JavaScript · Web Components</sub> |
| [**pixel-trophies**](https://github.com/RobertoBarbosa-AurTTY/pixel-trophies) | Dark pixel-art trophies for a GitHub profile README, ranks C to SSS: one dependency-free Python file that draws pure SVG in your own GitHub Action (the ones below). <br/><sub>Python · SVG · GitHub Actions</sub> |
| [**bectl-diff**](https://github.com/RobertoBarbosa-AurTTY/bectl-diff) | See what changed between two FreeBSD ZFS boot environments (base system, packages, /etc) and clean up the ones pkg-be-plugin leaves behind. <br/><sub>POSIX sh · FreeBSD · ZFS</sub> |

---

### GitHub Trophies

<p align="center">
  <img src="assets/pixel-trophies.svg" alt="Pixel-art GitHub trophies"/>
</p>

<p align="center">
  <img src="assets/streak.svg" alt="GitHub streak"/>
</p>

<p align="center"><sub>Pixel-art trophies drawn by my own <a href="https://github.com/RobertoBarbosa-AurTTY/pixel-trophies">pixel-trophies</a>, refreshed daily by a GitHub Action.</sub></p>

---

### Skills

| Area | Technologies |
|:--|:--|
| Languages | TypeScript, Java, Python, Dart |
| Backend | Node.js, Bun, Express, REST, SOAP, Zod, OpenAPI, Sequelize |
| Front-end & mobile | React, Next.js, Flutter |
| Data & cloud | MySQL, PostgreSQL, Oracle, Redis, AWS S3, Docker |
| Observability | Grafana, Dozzle, structured logging, memory profiling |
| AI tooling | Claude Code, MCP, custom agents and skills, multi-model routing (Claude, DeepSeek, Grok) |

---

### Education

**B.Sc. in Software Engineering** · *In progress*

---

<p align="center">
  <sub>Open to conversations about backend engineering, AI-assisted development and open-source collaboration.</sub>
</p>
