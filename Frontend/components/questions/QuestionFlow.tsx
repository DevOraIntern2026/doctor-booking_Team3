"use client";

import { useState } from "react";

import IntroScreen from "./screens/IntroScreen";
import InputScreen from "./screens/InputScreen";
import SuccessScreen from "./screens/SuccessScreen";

export default function QuestionFlow() {
  const [currentStep, setCurrentStep] = useState(1);

  const handleNext = () => {
    setCurrentStep((prev) => prev + 1);
  };

  if (currentStep === 1) {
    return <IntroScreen onNext={handleNext} />;
  }

  if (currentStep === 2) {
    return <InputScreen onNext={handleNext} />;
  }

  return <SuccessScreen />;
}