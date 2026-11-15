type PaywallListener = () => void;

const listeners = new Set<PaywallListener>();

export function showPaywall() {
  listeners.forEach((listener) => listener());
}

export function onPaywall(listener: PaywallListener): () => void {
  listeners.add(listener);
  return () => {
    listeners.delete(listener);
  };
}
