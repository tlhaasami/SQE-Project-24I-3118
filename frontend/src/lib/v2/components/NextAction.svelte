<script lang="ts">
  import { resolve } from '$app/paths';
  import { asInternalPath } from '#lib/utils/paths.js';
  /**
   * The signature element. One per record, at the top, always a verb.
   * This is the one place ember earns its keep on a record page: it is
   * literally "the thing that needs you".
   *
   * Give it an `href` and the action becomes a link. Without one it stays a
   * button, which on the fixture pages goes nowhere. Fine while a page is a
   * sandbox, not fine once the record it names is real and one click away.
   */
  let {
    label = 'Next action',
    text,
    action = null,
    href = null,
    secondary = null,
    tone = 'ember'
  }: {
    label?: string;
    text: string;
    action?: string | null;
    href?: string | null;
    secondary?: string | null;
    tone?: 'ember' | 'rust';
  } = $props();

  let accent = $derived(tone === 'rust' ? 'var(--v2-rust)' : 'var(--v2-ember)');
  // The 10px label as text: ember on its own 9% tint is 3.05:1, below the
  // 4.5:1 WCAG 1.4.3 needs. Mixed 30% toward ink it is 4.99:1 and still reads
  // as ember (DEF-A3A-003). Rust already passes and is left alone.
  let labelColor = $derived(
    tone === 'rust' ? 'var(--v2-rust)' : 'color-mix(in srgb, var(--v2-ember) 70%, var(--v2-ink))'
  );
</script>

<div
  class="v2-next"
  style={tone === 'rust'
    ? 'background:color-mix(in srgb, var(--v2-rust) 9%, transparent);border-color:color-mix(in srgb, var(--v2-rust) 28%, transparent)'
    : ''}
>
  <div class="v2-next-body">
    <div class="v2-label" style="color:{labelColor}">{label}</div>
    <div class="v2-next-text">{text}</div>
  </div>
  {#if action && href}
    <a
      class="v2-btn v2-btn-primary"
      href={resolve(asInternalPath(href))}
      style={tone === 'rust' ? `background:${accent};border-color:${accent}` : ''}
    >
      {action}
    </a>
  {:else if action}
    <button
      class="v2-btn v2-btn-primary"
      style={tone === 'rust' ? `background:${accent};border-color:${accent}` : ''}
    >
      {action}
    </button>
  {/if}
  {#if secondary}
    <button class="v2-btn">{secondary}</button>
  {/if}
</div>
