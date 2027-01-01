# Iris · The illustrator

<p align="center"><img src="../images/posters/iris.webp" alt="Iris paints a rainbow over a floating temple" width="300"></p>

Available in [Desktop beta.26](../desktop.md) and [Web](../web.md) or [CLI](../cli.md) installed [from main](../setup.md#source-install). Stable Web/CLI v0.4.0 does not register Iris.

Choose **Iris** when you want an image file. Choose [Apollo](apollo.md) for ideas, a storyboard or a written prompt. For an existing image or PDF, use the [file reader](../workflows.md#images-and-pdfs).

## Make a first illustration

1. Save a Gemini or OpenAI connection. Use **Settings → Setup** on the Web or **Models & connections** on Desktop.
2. Open **Settings → Media** on the Web or **Capabilities → Media** on Desktop. Under **Iris · Art studio**, select an image provider and a model your account can access. Click **Save Iris settings**. Saving only stores the selection.
3. Choose Iris and enter the complete brief. For example, try *A watercolour temple on a hill after rain, with a rainbow over the olive trees.* In Art studio you can also choose the aspect ratio.
4. Confirm the generation request to send the brief to the provider. This can incur a charge. Preview the result and save the image where you need it.

[Iris settings card](../images/pantheon-iris.png) · [Web settings](../images/pantheon-media.jpg) · [Desktop settings](../desktop/iris-media.png) · [中文设置说明](../workflows.zh-CN.md)

## From the terminal

Use the same workspace as your saved connection. These commands inspect and change local settings without generating an image.

```sh
pantheon media status
pantheon media setup image
```

To check access, run the following command and confirm only if you want to generate a real image. The CLI reports the local output path.

```sh
pantheon media test image --prompt "A watercolour temple after rain"
```

For a direct task, `pantheon ask --role iris "A watercolour temple after rain"` requests an image immediately. Running both commands can incur two charges.

## What stays separate

- Changing the four chat models leaves Iris unchanged. Each workspace remembers its last saved image model for each image provider.
- A Google AI Studio key can serve Gemini chat, image generation and file analysis. Each capability has its own access check. A successful chat test alone gives no evidence of image access.
- A direct Iris request uses the current brief. Include important details from earlier drafts. Hermes limits generation to one image attempt per task and records the attempt for recovery.
- A missing key, a disabled connection, insufficient access or a budget limit can block generation. Check the saved connection and model before retrying.

[Role implementation](../../pantheon/roles/iris.py) · [Media service](../../pantheon/core/media.py) · [All eight roles](README.md)
