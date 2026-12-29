# Help: rlk-walkthrough

**What it does.** Makes one interactive page that explains a change: why it exists, where it is, how it works, what
could go wrong, and what is not proven.

**Use it when** you are about to review a pull request, or want to learn a part of the code.

## How to call it

| You type | What happens |
| --- | --- |
| `/rlk-walkthrough` | The pull request of this branch, or the branch against its base. It asks which views you want |
| `/rlk-walkthrough 128` | Pull request 128 |
| `/rlk-walkthrough my-branch` | A branch, or a commit |
| `/rlk-walkthrough src/claims` | A file or folder, without a change: to learn that part |
| `/rlk-walkthrough 128 --view intent,risk` | Only the views you name |
| `/rlk-walkthrough 128 --all` | All eight views |
| `/rlk-walkthrough 128 --guide` | Also walks you through it in the chat, one stop at a time |
| `/rlk-walkthrough 128 --unattended` | Asks nothing, and makes all views. For a hook or a scheduled run |

## Which view to choose

| View | Its question | Choose it when |
| --- | --- | --- |
| `intent` | Why does this exist? | Nobody can say what the change is for |
| `map` | Where is everything? | Many files, or a part of the code you do not know |
| `story` | How does it work? | The logic is hard to follow |
| `standards` | Is it good? | You do not know what good looks like here |
| `risk` | What could hurt us? | Sign-in, money, personal data, migrations, anything hard to undo |
| `design` | Is it what we agreed? | A design was agreed before the build |
| `proof` | How do we know it works? | Tests are green, and nobody trusts them |
| `onboarding` | How do I learn this part? | Someone is new, or it is a module and not a change |

Not sure: leave `--view` out. It looks at the change, and suggests two to four.

## Which diagram it adds

The page draws a map and short stories by itself. For more detail it adds one page of the Technical Design Kit:

| The change is about | Diagram |
| --- | --- |
| Calls between parts, waiting, transactions, retries | Request flow |
| A process with decisions | Flowchart |
| An agent graph | Agent graph |
| Services, stores, what runs where | Architecture |
| Tables and relations | Database |
| The way to production | Release pipeline |

## What you get

`.walkthroughs/pr-128/walkthrough.html`: one file that opens from disk. Nothing in that folder is committed.

## What it never does

It changes no code, posts nothing and approves nothing. It does not run the code of the change.

## Needs

The Technical Design Kit, for the detailed diagrams. Without it the page is made without them, and says so.
