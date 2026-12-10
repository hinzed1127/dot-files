-- Match Ghostty: cmd+opt+left/right switch tabs.
-- This replaces Rex's default use of these keys for pane focus.
rex.bind("alt+cmd+left", "client.tab.previous")
rex.bind("alt+cmd+right", "client.tab.next")

-- Clears screen and scrollback like `clear`. Ctrl+L only redraws the
-- screen, leaving old output in scrollback.
rex.action{
  name = "clear_terminal",
  title = "Clear Terminal",
  run = function(ctx)
    return rex.block.call("com.superlogical.terminal", "clear", { block_id = ctx.block_id })
  end,
}

-- Cmd+K clears the terminal, replacing Rex's default Change Session.
-- Sessions are still reachable via Cmd+P (Go to Anything).
rex.bind("cmd+k", "clear_terminal")
