"""
Static roadmap definitions.

Keeping data separate from business logic (services.py) makes it easy to:
  - Add new roadmaps without touching service code
  - Replace with DB-backed RoadmapTemplate records in the future
  - Test services independently of data content
"""
from typing import Optional

BASE_ROADMAPS: list[dict] = [
    {
        "id": "web-dev", "name": "Full Stack Web Dev", "icon": "💻",
        "desc": "Internet basics → Job-ready Full Stack Developer",
        "color": "#00D4AA", "source": "roadmap.sh/full-stack",
        "cities": [
            {"id": 1, "name": "Kashmir", "state": "J&K", "pos": {"x": 46, "y": 8}, "color": "#3B82F6", "emoji": "🏔️",
             "topics": [
                 {"id": "t1", "name": "How the Internet Works", "desc": "DNS, TCP/IP, HTTP/HTTPS, client-server model, packets, routing", "resources": [{"label": "MDN: How the Web works", "url": "https://developer.mozilla.org/en-US/docs/Learn/Getting_started_with_the_web/How_the_Web_works"}, {"label": "roadmap.sh: How Internet Works", "url": "https://roadmap.sh/guides/what-is-internet"}]},
                 {"id": "t2", "name": "HTTP Methods & Status Codes", "desc": "GET POST PUT DELETE PATCH; 1xx 2xx 3xx 4xx 5xx codes, headers, caching", "resources": [{"label": "MDN: HTTP request methods", "url": "https://developer.mozilla.org/en-US/docs/Web/HTTP/Methods"}, {"label": "MDN: HTTP status codes", "url": "https://developer.mozilla.org/en-US/docs/Web/HTTP/Status"}]},
                 {"id": "t3", "name": "Browsers & DevTools", "desc": "Chrome DevTools, console, network tab, elements inspector, debugging", "resources": [{"label": "Chrome DevTools Docs", "url": "https://developer.chrome.com/docs/devtools/"}, {"label": "MDN: Firefox Developer Tools", "url": "https://extensionworkshop.com/documentation/develop/firefox-developer-tools/"}]},
             ]},
            {"id": 2, "name": "Himachal", "state": "HP", "pos": {"x": 36, "y": 24}, "color": "#22C55E", "emoji": "🌲",
             "topics": [
                 {"id": "t4", "name": "HTML5 Structure", "desc": "Semantic tags (header, nav, main, article, section), forms with validation, tables, accessibility best practices, ARIA attributes", "resources": [{"label": "MDN: HTML basics", "url": "https://developer.mozilla.org/en-US/docs/Learn/Getting_started_with_the_web/HTML_basics"}, {"label": "W3Schools: HTML Tutorial", "url": "https://www.w3schools.com/html/"}, {"label": "web.dev: Accessibility", "url": "https://web.dev/learn/accessibility/"}]},
                 {"id": "t5", "name": "CSS Fundamentals", "desc": "Box model, selectors, specificity, Flexbox layouts, CSS Grid systems, positioning (static, relative, absolute, fixed), transitions and animations", "resources": [{"label": "MDN: CSS first steps", "url": "https://developer.mozilla.org/en-US/docs/Learn/CSS/First_steps"}, {"label": "CSS-Tricks: Flexbox Guide", "url": "https://css-tricks.com/snippets/css/a-guide-to-flexbox/"}, {"label": "CSS Grid Garden", "url": "https://cssgridgarden.com/"}]},
                 {"id": "t6", "name": "Responsive Design", "desc": "Media queries, mobile-first approach, viewport units (vw, vh), fluid typography with clamp(), responsive images with srcset, breakpoint strategies", "resources": [{"label": "MDN: Responsive design", "url": "https://developer.mozilla.org/en-US/docs/Learn/CSS/CSS_layout/Responsive_Design"}, {"label": "web.dev: Responsive design", "url": "https://web.dev/learn/design/"}, {"label": "Responsive Web Design Basics", "url": "https://web.dev/articles/responsive-web-design-basics"}]},
             ]},
            {"id": 3, "name": "Delhi", "state": "Delhi", "pos": {"x": 53, "y": 32}, "color": "#F59E0B", "emoji": "🏛️",
             "topics": [
                 {"id": "t7", "name": "JS Fundamentals", "desc": "Variables (let, const, var), functions and arrow functions, closures, scope chain, hoisting behavior, 'this' keyword context", "resources": [{"label": "MDN: JavaScript basics", "url": "https://developer.mozilla.org/en-US/docs/Learn/Getting_started_with_the_web/JavaScript_basics"}, {"label": "javascript.info", "url": "https://javascript.info/"}, {"label": "Eloquent JavaScript", "url": "https://eloquentjavascript.net/"}]},
                 {"id": "t8", "name": "ES6+ Features", "desc": "Arrow functions, destructuring assignments, spread/rest operators, template literals, ES modules, classes, generators and iterators", "resources": [{"label": "javascript.info: ES6 Features", "url": "https://javascript.info/"}, {"label": "MDN: JavaScript Modules", "url": "https://developer.mozilla.org/en-US/docs/Web/JavaScript/Guide/Modules"}, {"label": "ES6 Features", "url": "http://es6-features.org/"}]},
                 {"id": "t9", "name": "Async JavaScript", "desc": "Callbacks, Promises (then, catch, finally), Async/Await syntax, event loop mechanics, microtasks vs macrotasks, error handling", "resources": [{"label": "javascript.info: Promises, async/await", "url": "https://javascript.info/async"}, {"label": "MDN: Asynchronous JavaScript", "url": "https://developer.mozilla.org/en-US/docs/Learn/JavaScript/Asynchronous"}, {"label": "Event Loop Explained", "url": "https://www.youtube.com/watch?v=8aGhZQkoFbQ"}]},
             ]},
            {"id": 4, "name": "Agra", "state": "UP", "pos": {"x": 57, "y": 40}, "color": "#F97316", "emoji": "🕌",
             "topics": [
                 {"id": "t10", "name": "DOM Manipulation", "desc": "querySelector/querySelectorAll, event listeners, event delegation patterns, classList API, creating and modifying elements, MutationObserver", "resources": [{"label": "MDN: Document Object Model", "url": "https://developer.mozilla.org/en-US/docs/Web/API/Document_Object_Model"}, {"label": "javascript.info: Document", "url": "https://javascript.info/document"}, {"label": "DOM Enlightenment", "url": "http://domenlightenment.com/"}]},
                 {"id": "t11", "name": "TypeScript Basics", "desc": "Static typing, interfaces vs types, generics, enums, type guards, utility types (Partial, Pick, Omit), strictNullChecks", "resources": [{"label": "TypeScript Handbook", "url": "https://www.typescriptlang.org/docs/handbook/intro.html"}, {"label": "TypeScript in 5 Minutes", "url": "https://www.typescriptlang.org/docs/handbook/typescript-in-5-minutes.html"}, {"label": "Type Challenges", "url": "https://github.com/type-challenges/type-challenges"}]},
                 {"id": "t12", "name": "Browser APIs", "desc": "LocalStorage/SessionStorage, Fetch API with error handling, History API (pushState), Web Workers for threading, IndexedDB basics", "resources": [{"label": "MDN: Web APIs", "url": "https://developer.mozilla.org/en-US/docs/Web/API"}, {"label": "MDN: Using Fetch", "url": "https://developer.mozilla.org/en-US/docs/Web/API/Fetch_API/Using_Fetch"}, {"label": "Web Storage API", "url": "https://developer.mozilla.org/en-US/docs/Web/API/Web_Storage_API"}]},
             ]},
            {"id": 5, "name": "Mumbai", "state": "MH", "pos": {"x": 30, "y": 55}, "color": "#EC4899", "emoji": "🌊",
             "topics": [
                 {"id": "t13", "name": "React Fundamentals", "desc": "Components (functional, class), props drilling, state management, hooks (useState, useEffect, useContext), JSX syntax, React 18 features (concurrent rendering)", "resources": [{"label": "React Quick Start Guide", "url": "https://react.dev/learn"}, {"label": "React Hooks Reference", "url": "https://react.dev/reference/react"}, {"label": "React Beta Docs", "url": "https://react.dev/"}]},
                 {"id": "t14", "name": "Next.js", "desc": "App Router architecture, Server-Side Rendering (SSR), Static Site Generation (SSG), Incremental Static Regeneration (ISR), API routes, metadata API, Suspense boundaries", "resources": [{"label": "Next.js Documentation", "url": "https://nextjs.org/docs"}, {"label": "Next.js Learn Course", "url": "https://nextjs.org/learn"}, {"label": "App Router Migration", "url": "https://nextjs.org/docs/app/building-your-application/upgrading/app-router-migration"}]},
                 {"id": "t15", "name": "State Management", "desc": "Context API patterns, Zustand for simple state, Redux Toolkit (slices, thunks), React Query for server state, state colocation principles", "resources": [{"label": "Zustand Documentation", "url": "https://zustand-demo.pmnd.rs/"}, {"label": "Redux Toolkit Docs", "url": "https://redux-toolkit.js.org/"}, {"label": "React Query Guide", "url": "https://tanstack.com/query/latest"}]},
             ]},
            {"id": 6, "name": "Bangalore", "state": "KA", "pos": {"x": 42, "y": 72}, "color": "#8B5CF6", "emoji": "🌺",
             "topics": [
                 {"id": "t16", "name": "Node.js & Express", "desc": "Routing patterns, middleware chain, REST API design principles, MVC architecture, error handling middleware, request validation, CORS configuration", "resources": [{"label": "Node.js Documentation", "url": "https://nodejs.org/en/docs/"}, {"label": "Express Guide", "url": "https://expressjs.com/en/guide/routing.html"}, {"label": "Express Best Practices", "url": "https://expressjs.com/en/advanced/best-practice-performance.html"}]},
                 {"id": "t17", "name": "Databases", "desc": "SQL fundamentals (JOIN types, indexes), PostgreSQL advanced features, MongoDB schema design, Prisma ORM (migrations, queries), relationships (1-1, 1-N, N-N)", "resources": [{"label": "Prisma Quickstart", "url": "https://www.prisma.io/docs/getting-started/quickstart"}, {"label": "PostgreSQL Tutorial", "url": "https://www.postgresqltutorial.com/"}, {"label": "MongoDB University", "url": "https://learn.mongodb.com/"}]},
                 {"id": "t18", "name": "Authentication", "desc": "JWT structure and validation, bcrypt for password hashing, session management, OAuth2 flow (authorization code), refresh token rotation, Role-Based Access Control (RBAC)", "resources": [{"label": "JWT.io Introduction", "url": "https://jwt.io/introduction"}, {"label": "MDN: HTTP Authentication", "url": "https://developer.mozilla.org/en-US/docs/Web/HTTP/Authentication"}, {"label": "OAuth 2.0 Simplified", "url": "https://aaronparecki.com/oauth-2-simplified/"}]},
             ]},
            {"id": 7, "name": "Kanyakumari", "state": "TN", "pos": {"x": 43, "y": 90}, "color": "#6366F1", "emoji": "🌅",
             "topics": [
                 {"id": "t19", "name": "CI/CD & Deployment", "desc": "GitHub Actions workflows, Docker containerization (multi-stage builds), deployment platforms (Vercel, Railway, Render), Nginx reverse proxy, PM2 process management", "resources": [{"label": "GitHub Actions Quickstart", "url": "https://docs.github.com/en/actions/quickstart"}, {"label": "Docker Docs: Get Started", "url": "https://docs.docker.com/get-started/"}, {"label": "Vercel Deployment", "url": "https://vercel.com/docs"}]},
                 {"id": "t20", "name": "System Design Basics", "desc": "Horizontal vs vertical scaling, caching strategies (Redis), CDN usage, load balancing algorithms, CAP theorem trade-offs, database sharding concepts", "resources": [{"label": "System Design Primer", "url": "https://github.com/donnemartin/system-design-primer"}, {"label": "AWS: What is Caching?", "url": "https://aws.amazon.com/caching/"}, {"label": "Web Scalability for Startup Engineers", "url": "https://www.amazon.com/Scalability-Startup-Engineers-Artur-Ejsmont/dp/0071843655"}]},
                 {"id": "t21", "name": "Job Readiness", "desc": "Portfolio website best practices, technical resume writing, GitHub profile optimization, LeetCode problem-solving strategies, system design interview prep, behavioral questions, networking tips", "resources": [{"label": "freeCodeCamp: Tech Resume guide", "url": "https://www.freecodecamp.org/news/how-to-write-a-technical-resume/"}, {"label": "LeetCode Practice", "url": "https://leetcode.com/"}, {"label": "Tech Interview Handbook", "url": "https://www.techinterviewhandbook.org/"}]},
             ]},
        ]
    },
    {
        "id": "backend", "name": "Backend Developer", "icon": "⚙️",
        "desc": "APIs, databases, system design — backend mastery",
        "color": "#F59E0B", "source": "roadmap.sh/backend",
        "cities": [
            {"id": 1, "name": "Kashmir", "state": "J&K", "pos": {"x": 46, "y": 8}, "color": "#3B82F6", "emoji": "🏔️",
             "topics": [
                 {"id": "b1", "name": "Internet & Networking", "desc": "TCP/IP protocols, DNS resolution process, HTTP/2 multiplexing, WebSocket full-duplex communication, REST principles vs GraphQL queries", "resources": [{"label": "MDN: HTTP/2", "url": "https://developer.mozilla.org/en-US/docs/Glossary/HTTP_2"}, {"label": "GraphQL Introduction", "url": "https://graphql.org/learn/"}, {"label": "WebSockets Guide", "url": "https://developer.mozilla.org/en-US/docs/Web/API/WebSockets_API"}]},
                 {"id": "b2", "name": "Linux & Shell", "desc": "Linux filesystem hierarchy, bash scripting fundamentals, cron job scheduling, systemd service management, text processing with grep/awk/sed", "resources": [{"label": "Linux Journey", "url": "https://linuxjourney.com/"}, {"label": "Bash Scripting Guide", "url": "https://tldp.org/LDP/Bash-Beginners-Guide/html/"}, {"label": "systemd for Administrators", "url": "https://www.freedesktop.org/wiki/Software/systemd/"}]},
                 {"id": "b3", "name": "Version Control", "desc": "Git internals (objects, refs, HEAD), branching strategies (feature branches, git-flow), interactive rebasing, GitHub/GitLab workflows, pull request best practices", "resources": [{"label": "Pro Git Book", "url": "https://git-scm.com/book/en/v2"}, {"label": "GitHub Flow", "url": "https://docs.github.com/en/get-started/using-github/github-flow"}, {"label": "Atlassian Git Tutorials", "url": "https://www.atlassian.com/git/tutorials"}]},
             ]},
            {"id": 2, "name": "Amritsar", "state": "Punjab", "pos": {"x": 35, "y": 17}, "color": "#22C55E", "emoji": "🛕",
             "topics": [
                 {"id": "b4", "name": "Node.js Core", "desc": "Event loop, streams, buffers, child processes, cluster", "resources": [{"label": "Node.js Event Loop", "url": "https://nodejs.org/en/learn/asynchronous-work/event-loop-timers-and-nexttick"}, {"label": "Node.js Streams Guide", "url": "https://nodejs.org/api/stream.html"}]},
                 {"id": "b5", "name": "Express.js", "desc": "Routing, middleware chain, error handling, MVC architecture", "resources": [{"label": "Express Routing", "url": "https://expressjs.com/en/guide/routing.html"}, {"label": "Express Middleware", "url": "https://expressjs.com/en/guide/using-middleware.html"}]},
                 {"id": "b6", "name": "REST API Design", "desc": "Resource naming, versioning, pagination, HATEOAS, OpenAPI", "resources": [{"label": "Microsoft: API Design", "url": "https://learn.microsoft.com/en-us/azure/architecture/best-practices/api-design"}, {"label": "OpenAPI Specification", "url": "https://swagger.io/specification/"}]},
             ]},
            {"id": 3, "name": "Delhi", "state": "Delhi", "pos": {"x": 53, "y": 32}, "color": "#F59E0B", "emoji": "🏛️",
             "topics": [
                 {"id": "b7", "name": "SQL & PostgreSQL", "desc": "JOINs, transactions, indexes, EXPLAIN ANALYZE, stored procs", "resources": [{"label": "PostgreSQL JOINs", "url": "https://www.postgresqltutorial.com/postgresql-tutorial/postgresql-joins/"}, {"label": "SQL Indexes Guide", "url": "https://www.use-the-index-luke.com/"}]},
                 {"id": "b8", "name": "MongoDB & Mongoose", "desc": "Schema design, aggregation pipeline, indexing, Atlas", "resources": [{"label": "MongoDB Schema Design", "url": "https://www.mongodb.com/developer/products/mongodb/schema-design-anti-patterns/"}, {"label": "Mongoose Getting Started", "url": "https://mongoosejs.com/docs/index.html"}]},
                 {"id": "b9", "name": "Redis & Caching", "desc": "Data structures, pub/sub, caching strategies, session storage", "resources": [{"label": "Redis Getting Started", "url": "https://redis.io/docs/latest/develop/get-started/"}, {"label": "Caching Strategies", "url": "https://aws.amazon.com/caching/caching-best-practices/"}]},
             ]},
            {"id": 4, "name": "Hyderabad", "state": "Telangana", "pos": {"x": 50, "y": 60}, "color": "#F97316", "emoji": "🏰",
             "topics": [
                 {"id": "b10", "name": "Auth & Security", "desc": "JWT, OAuth2, bcrypt, HTTPS, rate limiting, OWASP Top 10", "resources": [{"label": "OWASP Top 10", "url": "https://owasp.org/www-project-top-ten/"}, {"label": "OAuth 2.0 Simplified", "url": "https://aaronparecki.com/oauth-2-simplified/"}]},
                 {"id": "b11", "name": "Microservices", "desc": "Service mesh, inter-service communication, API gateway, sagas", "resources": [{"label": "Microservices Patterns", "url": "https://microservices.io/"}, {"label": "Saga Pattern", "url": "https://microservices.io/patterns/data/saga.html"}]},
                 {"id": "b12", "name": "Message Queues", "desc": "RabbitMQ, Apache Kafka basics, async processing, dead letter queues", "resources": [{"label": "RabbitMQ Tutorials", "url": "https://www.rabbitmq.com/tutorials"}, {"label": "Kafka Introduction", "url": "https://kafka.apache.org/documentation/#intro"}]},
             ]},
            {"id": 5, "name": "Kanyakumari", "state": "TN", "pos": {"x": 43, "y": 90}, "color": "#6366F1", "emoji": "🌅",
             "topics": [
                 {"id": "b13", "name": "Docker & Kubernetes", "desc": "Containerization, orchestration, Helm charts, service mesh", "resources": [{"label": "Docker Get Started", "url": "https://docs.docker.com/get-started/"}, {"label": "Kubernetes Basics", "url": "https://kubernetes.io/docs/tutorials/kubernetes-basics/"}]},
                 {"id": "b14", "name": "CI/CD Pipelines", "desc": "GitHub Actions, Jenkins, automated testing, blue-green deployment", "resources": [{"label": "GitHub Actions Docs", "url": "https://docs.github.com/en/actions"}, {"label": "Martin Fowler: CI", "url": "https://martinfowler.com/articles/continuousIntegration.html"}]},
                 {"id": "b15", "name": "System Design", "desc": "Scalability patterns, DB sharding, consistent hashing, CAP", "resources": [{"label": "System Design Primer", "url": "https://github.com/donnemartin/system-design-primer"}, {"label": "Consistent Hashing", "url": "https://en.wikipedia.org/wiki/Consistent_hashing"}]},
             ]},
        ]
    },
    {
        "id": "devops", "name": "DevOps & Cloud", "icon": "☁️",
        "desc": "Cloud, containers, CI/CD — infrastructure at scale",
        "color": "#3B82F6", "source": "roadmap.sh/devops",
        "cities": [
            {"id": 1, "name": "Kashmir", "state": "J&K", "pos": {"x": 46, "y": 8}, "color": "#3B82F6", "emoji": "🏔️",
             "topics": [
                 {"id": "d1", "name": "Linux & Shell Scripting", "desc": "Bash, zsh, cron jobs, systemd, file permissions, processes", "resources": [{"label": "Bash Guide", "url": "https://mywiki.wooledge.org/BashGuide"}, {"label": "Linux Systemd Guide", "url": "https://www.digitalocean.com/community/tutorials/understanding-systemd-units-and-unit-files"}]},
                 {"id": "d2", "name": "Networking Fundamentals", "desc": "Subnets, VPC, NAT, DNS, load balancers, firewalls, OSI model", "resources": [{"label": "AWS: What is a VPC?", "url": "https://docs.aws.amazon.com/vpc/latest/userguide/what-is-amazon-vpc.html"}, {"label": "Cloudflare: DNS Guide", "url": "https://www.cloudflare.com/learning/dns/what-is-dns/"}]},
                 {"id": "d3", "name": "Git & GitHub Advanced", "desc": "Hooks, Actions, protected branches, monorepo strategies", "resources": [{"label": "Pro Git Book: Git Hooks", "url": "https://git-scm.com/book/en/v2/Customizing-Git-Git-Hooks"}, {"label": "Monorepo Guide", "url": "https://monorepo.tools/"}]},
             ]},
            {"id": 2, "name": "Delhi", "state": "Delhi", "pos": {"x": 53, "y": 32}, "color": "#F59E0B", "emoji": "🏛️",
             "topics": [
                 {"id": "d4", "name": "Docker", "desc": "Images, containers, compose, multi-stage builds, volumes, networks", "resources": [{"label": "Docker Multi-stage Builds", "url": "https://docs.docker.com/build/building/multi-stage/"}, {"label": "Docker Compose Reference", "url": "https://docs.docker.com/compose/compose-file/"}]},
                 {"id": "d5", "name": "Kubernetes", "desc": "Pods, deployments, services, ingress, HPA, persistent volumes", "resources": [{"label": "Kubernetes Deployments", "url": "https://kubernetes.io/docs/concepts/workloads/controllers/deployment/"}, {"label": "Kubernetes Services", "url": "https://kubernetes.io/docs/concepts/services-networking/service/"}]},
                 {"id": "d6", "name": "Helm & GitOps", "desc": "Charts, templating, ArgoCD, Flux, progressive delivery", "resources": [{"label": "Helm Quickstart", "url": "https://helm.sh/docs/intro/quickstart/"}, {"label": "ArgoCD Getting Started", "url": "https://argo-cd.readthedocs.io/en/stable/getting_started/"}]},
             ]},
            {"id": 3, "name": "Bangalore", "state": "KA", "pos": {"x": 42, "y": 72}, "color": "#8B5CF6", "emoji": "🌺",
             "topics": [
                 {"id": "d7", "name": "AWS Core Services", "desc": "EC2, S3, RDS, Lambda, VPC, IAM, CloudWatch, Route 53", "resources": [{"label": "AWS EC2 Tutorials", "url": "https://docs.aws.amazon.com/AWSEC2/latest/UserGuide/EC2_GetStarted.html"}, {"label": "AWS IAM Best Practices", "url": "https://docs.aws.amazon.com/IAM/latest/UserGuide/best-practices.html"}]},
                 {"id": "d8", "name": "CI/CD Pipelines", "desc": "GitHub Actions, Jenkins, CircleCI, ArgoCD, release strategies", "resources": [{"label": "GitHub Actions Guide", "url": "https://docs.github.com/en/actions"}, {"label": "CI/CD Concepts", "url": "https://www.redhat.com/en/topics/devops/what-is-ci-cd"}]},
                 {"id": "d9", "name": "Monitoring & Observability", "desc": "Prometheus, Grafana, ELK stack, Jaeger, SLIs/SLOs/SLAs", "resources": [{"label": "Prometheus Getting Started", "url": "https://prometheus.io/docs/introduction/first_steps/"}, {"label": "Grafana Tutorials", "url": "https://grafana.com/docs/grafana/latest/tutorials/"}]},
             ]},
            {"id": 4, "name": "Kanyakumari", "state": "TN", "pos": {"x": 43, "y": 90}, "color": "#6366F1", "emoji": "🌅",
             "topics": [
                 {"id": "d10", "name": "Infrastructure as Code", "desc": "Terraform, Ansible, Pulumi, CloudFormation, state management", "resources": [{"label": "Terraform Intro", "url": "https://developer.hashicorp.com/terraform/intro"}, {"label": "Ansible Getting Started", "url": "https://docs.ansible.com/ansible/latest/getting_started/index.html"}]},
                 {"id": "d11", "name": "Security & Compliance", "desc": "DevSecOps, SAST/DAST, secrets management, SOC2, zero trust", "resources": [{"label": "DevSecOps Introduction", "url": "https://www.redhat.com/en/topics/devops/what-is-devsecops"}, {"label": "OWASP DevSecOps Guideline", "url": "https://owasp.org/www-project-devsecops-guideline/"}]},
                 {"id": "d12", "name": "Site Reliability Engineering", "desc": "Incident management, chaos engineering, capacity planning, runbooks", "resources": [{"label": "Google SRE Book", "url": "https://sre.google/sre-book/table-of-contents/"}, {"label": "Chaos Engineering Intro", "url": "https://principlesofchaos.org/"}]},
             ]},
        ]
    },
]

# Build a lookup dict for O(1) access by roadmap ID
_ROADMAP_INDEX: dict[str, dict] = {rm["id"]: rm for rm in BASE_ROADMAPS}


def get_roadmap_data(roadmap_id: str, custom: Optional[dict] = None) -> dict:
    """Return roadmap dict. Custom roadmap takes priority over built-in."""
    if custom:
        return custom
    return _ROADMAP_INDEX.get(roadmap_id, BASE_ROADMAPS[0])


def list_roadmaps(user_roadmap_id: str = "web-dev") -> list[dict]:
    """Return summary list of all roadmaps with metadata."""
    return [
        {
            **{k: v for k, v in rm.items() if k != "cities"},
            "city_count": len(rm["cities"]),
            "topic_count": sum(len(c["topics"]) for c in rm["cities"]),
            "is_active": rm["id"] == user_roadmap_id,
        }
        for rm in BASE_ROADMAPS
    ]
