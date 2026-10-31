import { Extension } from "@tiptap/core";

export const TabKey = Extension.create({
  name: "tabKey",
  priority: 50,

  addKeyboardShortcuts() {
    return {
      Tab: ({ editor }) => {
        if (!editor.isEditable) return false;
        if (editor.isActive("codeBlock")) return editor.commands.insertContent("\t");
        editor.commands.sinkListItem("listItem");
        return true;
      },
      "Shift-Tab": ({ editor }) => {
        if (!editor.isEditable) return false;
        editor.commands.liftListItem("listItem");
        return true;
      },
    };
  },
});
