import React from "react";
import { render } from "@testing-library/react-native";
import { ThemeProvider } from "../../theme/ThemeProvider";
import { useAuthStore } from "../../store/authStore";
import { WatermarkOverlay } from "../WatermarkOverlay";

describe("WatermarkOverlay", () => {
  afterEach(() => {
    useAuthStore.setState({ user: null });
  });

  it("renders nothing when unauthenticated", async () => {
    useAuthStore.setState({ user: null });
    const { queryByTestId } = await render(
      <ThemeProvider>
        <WatermarkOverlay />
      </ThemeProvider>
    );
    expect(queryByTestId("watermark-overlay")).toBeNull();
  });

  it("renders subscriber email and short ID when authenticated", async () => {
    useAuthStore.setState({
      user: {
        id: "1234abcd-5678-90ef-1234-567890abcdef",
        email: "student@mediq.local",
        full_name: "Aisha Khan",
        is_staff: false,
        date_joined: "2026-01-01T00:00:00Z",
        profile: {
          primary_exam_id: null,
          target_exam_ids: [],
          theme_preference: "SYSTEM",
          updated_at: "2026-01-01T00:00:00Z",
        },
      },
    });

    const { getByTestId, getAllByText } = await render(
      <ThemeProvider>
        <WatermarkOverlay />
      </ThemeProvider>
    );

    expect(getByTestId("watermark-overlay")).toBeTruthy();
    expect(getAllByText(/student@mediq\.local · 1234ABCD/).length).toBeGreaterThan(0);
  });
});
