import React from "react";
import { fireEvent, render } from "@testing-library/react-native";
import { ThemeProvider } from "../../theme/ThemeProvider";
import { MCQCard } from "../MCQCard";
import { SessionQuestionItem } from "../../types/api";

jest.mock("@expo/vector-icons", () => ({
  Ionicons: "Ionicons",
}));

const sampleItem: SessionQuestionItem = {
  id: "sq-1",
  order: 1,
  question_id: "q-1",
  public_code: "MIQ-000001",
  stem: "Which ion current drives Phase 2 plateau of the ventricular action potential?",
  stem_image: null,
  options: [
    { id: "opt-a", label: "A", text: "Sodium influx", image: null, display_order: 1, is_correct: false },
    { id: "opt-b", label: "B", text: "L-type calcium influx", image: null, display_order: 2, is_correct: true },
  ],
  selected_option: null,
  is_flagged: false,
  is_bookmarked: false,
  time_spent_seconds: 0,
  revealed_is_correct: null,
  explanation: null,
  reference: null,
};

describe("MCQCard", () => {
  it("renders question stem and invokes onSelectOption", async () => {
    const onSelect = jest.fn();
    const { getByText, queryByText } = await render(
      <ThemeProvider>
        <MCQCard
          item={sampleItem}
          index={0}
          total={5}
          onSelectOption={onSelect}
          onToggleBookmark={jest.fn()}
          onToggleFlag={jest.fn()}
        />
      </ThemeProvider>
    );

    expect(getByText(/MIQ-000001/)).toBeTruthy();
    expect(queryByText("Reference:")).toBeNull();
    await fireEvent.press(getByText("L-type calcium influx"));
    expect(onSelect).toHaveBeenCalledWith("opt-b");
  });

  it("displays explanation and reference when revealed", async () => {
    const revealed: SessionQuestionItem = {
      ...sampleItem,
      selected_option: "opt-b",
      revealed_is_correct: true,
      explanation: "L-type calcium channels maintain the plateau.",
      reference: "Medical Physiology",
    };

    const { getByText } = await render(
      <ThemeProvider>
        <MCQCard
          item={revealed}
          index={0}
          total={5}
          onSelectOption={jest.fn()}
          onToggleBookmark={jest.fn()}
          onToggleFlag={jest.fn()}
        />
      </ThemeProvider>
    );

    expect(getByText("Correct")).toBeTruthy();
    expect(getByText(/L-type calcium channels/)).toBeTruthy();
    expect(getByText(/Medical Physiology/)).toBeTruthy();
  });
});
