Component({
  properties: {
    show: {
      type: Boolean,
      value: false
    },
    items: {
      type: Array,
      value: []
    },
    totalCount: {
      type: Number,
      value: 0
    },
    totalPrice: {
      type: String,
      value: '0.00'
    }
  },

  methods: {
    noop() {},

    onClose() {
      this.triggerEvent('onClose');
    },

    onIncrease(e) {
      const key = e.currentTarget.dataset.key;
      this.triggerEvent('onIncrease', { key });
    },

    onDecrease(e) {
      const key = e.currentTarget.dataset.key;
      this.triggerEvent('onDecrease', { key });
    },

    onClear() {
      this.triggerEvent('onClear');
    },

    onCheckout() {
      this.triggerEvent('onCheckout');
    }
  }
});
