import axios, { AxiosError } from "axios";
import { describe, expect, it } from "vitest";

import { parseClinicalTemplateApiError } from "@/lib/clinical-template-api-errors";

function axiosErrorWithData(data: unknown): AxiosError {
  const error = new AxiosError("Request failed with status code 400");
  error.response = {
    data,
    status: 400,
    statusText: "Bad Request",
    headers: {},
    config: { headers: new axios.AxiosHeaders() },
  };
  return error;
}

describe("parseClinicalTemplateApiError", () => {
  it("returns the identical-template detail message for the toaster", () => {
    expect(
      parseClinicalTemplateApiError(
        axiosErrorWithData({
          detail: "An identical prescription template already exists.",
        }),
      ),
    ).toBe("An identical prescription template already exists.");
  });

  it("returns the empty-template field error for the toaster", () => {
    expect(
      parseClinicalTemplateApiError(
        axiosErrorWithData({
          template_data: ["Template data must not be empty."],
        }),
      ),
    ).toBe("Template data must not be empty.");
  });

  it("still returns the existing duplicate-name field error", () => {
    expect(
      parseClinicalTemplateApiError(
        axiosErrorWithData({
          name: ["A clinical template with this name already exists for this doctor."],
        }),
      ),
    ).toBe("A clinical template with this name already exists for this doctor.");
  });
});
