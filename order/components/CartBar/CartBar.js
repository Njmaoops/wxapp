Component({
  properties: {
    totalCount: {
      type: Number,
      value: 0
    }
  },

  methods: {
    onCartTap() {
      this.triggerEvent('onCartTap');
    }
  }
});
