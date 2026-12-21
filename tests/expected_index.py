"""Every definition outside the tests, per project, written out by hand."""

EXPECTED = {
    "shop": {
        "app.py": "add show_cart apply_code buy history dispatch main",
        "cart.py": "Cart Cart.__init__ Cart.add Cart.subtotal Cart.clear",
        "checkout.py": "checkout format_order format_history",
        "pricing.py": "price_with_tax money load_codes apply_discount",
        "flags.py": "FeatureDisabled is_enabled",
    },
    "wizard": {
        "flow.py": "Wizard Wizard.__init__ Wizard.next Wizard.back Wizard._pop_history "
                   "Wizard._clear_answer run preview main",
        "render.py": "render_progress render_step render_summary",
        "steps.py": "Step is_valid",
        "flags.py": "FeatureDisabled is_enabled",
    },
    "notes": {
        "app.py": "format_note add_command list_command tag_command export_command main",
        "export.py": "to_csv csv_row write_file",
        "store.py": "load_notes save_notes add_note list_notes add_tag has_tag normalize_tag",
        "flags.py": "FeatureDisabled is_enabled",
    },
}
